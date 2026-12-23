"""One hedged path, settled exactly: the hedge account of S09 with the accepted S03, S04 and S06 engines.

The simulator says which trades were made and which dollars were sold on which day. Here those are only
instructions. The exact account prices, margins and pays them again; the fund receives the BOB as dated
transfers through the S03 ledger; the importer's daily USD limit rises by the dollars sold that day in the
S04 supply book; and the S06 rule decides again from the fund it sees. A decision sees the fund as it
stands, never a transfer that has not happened.
"""

from __future__ import annotations

import decimal
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

import numpy as np

from bdpl.hedge.account import Account, run_tape
from bdpl.hedge.contracts import CounterpartyDefault, Exposure, Fund, HedgeTape, Instrument, LegValue, Mandate, MarginTerms, Mark, Open, Terms, Transfer
from bdpl.hedge.kernel import LOT, Months, Trades
from bdpl.hedge.quotes import Quotes
from bdpl.ledger import engine as s03
from bdpl.ledger.supply import engine as s04
from bdpl.ledger.supply.contracts import FxRegime, SupplyTape
from bdpl.policies.stabilize.contracts import Arm, ControlTape, Funding
from bdpl.policies.stabilize.controllers import FundView, Information, State, decide
from bdpl.policies.stabilize.engine import ZERO, ArmRun, ControlError, DayRow, Environment, FundPlanner, ledger_tape, supply_tape
from bdpl.policies.stabilize.reports import arm_report
from bdpl.pricing.contracts import Currency
from bdpl.pricing.engine import CONTEXT
from bdpl.scenarios.sampler import Paths

SELLER, EXCHANGE = "option seller (hypothetical)", "futures exchange (hypothetical)"
D = lambda x: Decimal(repr(float(x)))
CENTS = lambda x: Decimal(f"{x:.2f}")


def hedge_tape(name: str, dates: list[date], p: Paths, bench: np.ndarray, columns: np.ndarray, months: Months, m: Mandate | None, terms: Terms,
               q: Quotes | None, usd: float, trades: Trades, tr: dict[str, np.ndarray], *, source: str) -> HedgeTape:
    """The simulator's trades and transfers as an exact account tape."""
    ev: list[Any] = [Fund(event_id="CAPITAL", on=dates[0], usd=D(usd), source="FISCAL_USD", authorization=source)]
    start = [dates[i] for i in months.first]
    if m:
        ev += [Exposure(event_id=f"EXPOSURE_{k:03d}", on=dates[0], month=d, litres=D(months.litres[k]), document="published import plan (scenario)")
               for k, d in enumerate(start)]
    live: list[tuple[str, int, float, float]] = []  # trade, month, call strike, put strike
    by_day: dict[int, list] = {}
    for x in trades.rows:
        by_day.setdefault(x[0], []).append(x)
    failed = False
    for t, day in enumerate(dates):
        c = columns[t]
        if m and (t in months.first or (t and c != columns[t - 1])):
            k, spot = int(months.of_day[t]), float(p.diesel[0, c])
            vals = []
            for tid, e, kc, kp in live:
                if e > k:
                    h = e - k
                    vals.append(LegValue(trade_id=tid, forward=D(spot * q.forward[h]), call=D(spot * q.call(h, np.array(kc / spot))) if kc else ZERO,
                                         put=D(spot * q.put(h, np.array(kp / spot))) if kp else ZERO))
            ev.append(Mark(event_id=f"MARK_{t:04d}", on=day, benchmark=D(bench[0, c]), values=tuple(vals)))
            if m.seller_fails_above_usd and not failed and t in months.first:
                pay = sum(x[2] * LOT * max(float(bench[0, c]) - x[4], 0) for x in trades.rows if x[1] == k)
                if pay > m.seller_fails_above_usd:
                    failed = True
                    ev.append(CounterpartyDefault(event_id="SELLER_FAILS", on=day, counterparty=SELLER, recovery=D(terms.recovery),
                                                  recovery_on=day + timedelta(days=terms.recovery_days)))
                    live = []
            live = [x for x in live if x[1] > k]
            for i, x in enumerate(by_day.get(t, [])):
                _, e, lots, f, kc, kp, prem = x
                tid, h = f"T{t:04d}_{e:03d}", e - k
                val = lambda leg, strike: D(spot * leg(h, np.array(strike / spot)))
                ev.append(Open(event_id=f"OPEN_{t:04d}_{i}", on=day, trade_id=tid, instrument=m.instrument, contracts=int(lots), covers=start[e], forward=D(f),
                               call_strike=D(kc) if m.instrument is not Instrument.FUTURES else None,
                               put_strike=D(kp) if m.instrument is Instrument.COLLAR else None, premium_usd_per_l=D(prem),
                               fee_usd=D(lots * terms.fee_usd_per_contract), call_value=val(q.call, kc) if kc else ZERO,
                               put_value=val(q.put, kp) if kp else ZERO, counterparty=EXCHANGE if m.instrument is Instrument.FUTURES else SELLER))
                live.append((tid, e, kc, kp))
        rate = CENTS(0) + Decimal(f"{p.fx[0, c]:.4f}")
        for key, why in (("for_claims", "CLAIMS"), ("for_imports", "IMPORTS")):
            if tr[key][0, t] > 0:
                ev.append(Transfer(event_id=f"{why}_{t:04d}", on=day, usd=CENTS(tr[key][0, t]), bob_per_usd=rate, purpose=why))
    return HedgeTape(tape_id=name, title=name, start=dates[0], end=dates[-1], margin=MarginTerms(initial_rate=D(terms.initial_margin)),
                     payout_lag_days=m.payout_lag_days if m else 0, events=tuple(ev))


def fund_transfers(a: Account) -> dict[date, Decimal]:
    """BOB that reach the fund: the same day when sold for claims, the next day when sold for imports."""
    out: dict[date, Decimal] = {}
    for e in a.journal:
        if e.what.startswith("USD sold for"):
            bob = next(x for acc, cur, x in e.legs if acc == "TRANSFERRED_TO_FUND" and cur == "BOB")
            on = e.on + timedelta(days=0 if e.what.endswith("CLAIMS") else 1)
            out[on] = out.get(on, ZERO) + bob
    return out


def _walk(env: Environment, arm: Arm, sold: tuple[Decimal, ...], extra: dict[date, Decimal]) -> tuple[list, list[DayRow]]:
    """The S06 fund loop, with dated transfers a decision cannot see in advance."""
    fund, spec, keep = FundPlanner(arm.fund.settlement_lag_days), arm.controller, env.keep
    funding = dict(extra)
    for f in arm.fund.funding:
        funding[f.on] = funding.get(f.on, ZERO) + f.amount_bob
    at = {ep.cutoff_date: k for k, ep in enumerate(env.epochs)}
    state, price, pending = State(env.initial_price), env.initial_price, {}
    decisions, rows = [], []
    for i, day in enumerate(env.dates):
        if day in at:
            k = at[day]
            ep, (known, latest, source, problems) = env.epochs[k], env.signals[k]
            to = env.epochs[k + 1].effective_from - timedelta(days=1) if k + 1 < len(env.epochs) else env.end
            plan = tuple((c, Decimal(env.demand[i + j])) for j, c in enumerate(known) if c.on <= to)
            info = Information(k, ep.cutoff_date, ep.cutoff_at, ep.published_at, ep.effective_from, to, ep.notice_days, ep.notice_ok, plan, latest,
                               source, problems)
            last = env.dates[i - 1]
            view = FundView(last, fund.cash, fund.owed(fund.receivable), fund.owed(fund.payable), fund.arrears(last), (), arm.fund.floor_bob)
            d, state = decide(state, info, view, spec, vat_rate=env.tax_rule.vat_rate, quantum=env.tax_rule.rounding.final_quantum)
            decisions.append(d)
            pending[ep.effective_from] = Decimal(d.price_after)
        price = pending.pop(day, price)
        cost, q = env.actual[i], sold[i]
        claim = q * (price * keep - cost.net)
        got = funding.get(day, ZERO)
        fund.cash += got
        fund.accrue(day, claim)
        collected, paid = fund.clear(day)
        rows.append(DayRow(day, price, cost.net, env.demand[i], q, claim, -q * cost.corridor_transfer(spec.corridor), got, collected, paid, fund.cash,
                           fund.cash + fund.owed(fund.receivable) - fund.owed(fund.payable), fund.arrears(day)))
    return decisions, rows


def _limits(st: SupplyTape, dates: list[date], quota: np.ndarray, extra: np.ndarray) -> SupplyTape:
    """The daily USD limit plus the dollars the account sold that day."""
    rates = {st.start: st.fx} | {e.on: e for e in st.events if isinstance(e, FxRegime)}
    fx, last, before = [], None, None
    for i, d in enumerate(dates):
        last = rates.get(d, last)
        lim = None if np.isnan(quota[i]) else CENTS(quota[i]) + CENTS(extra[i])
        now = (last.bob_per_usd, lim)
        if now != before:
            fx.append(last.model_copy(update={"on": d, "event_id": f"FX_{d:%Y%m%d}", "daily_quota_usd": lim, "frozen": lim == 0}))
        before = now
    rest = [e for e in st.events if not isinstance(e, FxRegime)]
    return st.model_copy(update={"fx": fx[0], "events": tuple(sorted([*fx[1:], *rest], key=lambda e: e.on))})


def settle(t: ControlTape, env: Environment, arm: Arm, account: Account, quota: np.ndarray, tr: dict[str, np.ndarray]) -> dict[str, Any]:
    """Settle everything again and measure the largest daily differences from the simulator."""
    extra = fund_transfers(account)
    dates = env.dates
    sales = tr["for_claims"][0] + tr["for_imports"][0]
    with decimal.localcontext(CONTEXT):
        sold = tuple(Decimal(int(x)) for x in np.rint(tr["sold"][0]))
        decisions, rows = _walk(env, arm, sold, extra)
        st, carry = supply_tape(env, t.tape_id, arm, t.supply, rows)
        supply = s04.simulate(_limits(st, dates, quota, sales))
        served = tuple(d.sold_l for d in supply.days)
        if served != sold:
            raise ControlError(f"{t.tape_id}/{arm.arm_id}: the supply engine serves other litres than the simulator from "
                               f"{next(d for d, a, b in zip(dates, served, sold) if a != b)}")
        paid_in = tuple(Funding(on=d, amount_bob=x, authorization="S09 hedge account: USD sold for BOB") for d, x in sorted(extra.items()) if d <= env.end)
        full = arm.model_copy(update={"fund": arm.fund.model_copy(update={"funding": (*arm.fund.funding, *paid_in)})})
        book = s03.settle(ledger_tape(env, t.tape_id, full, rows))
        run = ArmRun(full, tuple(decisions), tuple(rows), book, supply, 1, carry)
        rep = arm_report(t, env, run)
    col = lambda f: np.array([float(f(r)) for r in run.rows])
    gap = lambda k, v: float(np.abs(tr[k][0] - v).max())
    days = account.days
    return {"days": len(dates), "price_gap": gap("price", col(lambda r: r.price)), "litres_gap": gap("sold", col(lambda r: r.sold)),
            "stock_gap": gap("stock", np.array([float(d.close_l) for d in supply.days])),
            "fund_gap_bob": max(gap("cash", col(lambda r: r.cash)), gap("arrears", col(lambda r: r.arrears))),
            "importer_gap_bob": gap("importer_cash", np.array([float(d.cash[Currency.BOB]) for d in supply.days])),
            "account_gap_usd": max(gap("usd_cash", np.array([float(d.cash) for d in days])), gap("collateral", np.array([float(d.collateral) for d in days])),
                                   gap("receivable", np.array([float(d.receivable) for d in days])), gap("unpaid", np.array([float(d.unpaid) for d in days]))),
            "journal_entries": len(account.journal), "transfers": len(extra), "trades": sum(1 for e in account.tape.events if isinstance(e, Open)),
            "failed_checks": [c["id"] for c in rep["checks"] if not c["passed"]]}


__all__ = ["fund_transfers", "hedge_tape", "run_tape", "settle"]
