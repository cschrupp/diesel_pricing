"""CHV-02: the three fixed USD corridors of R40 at 100% and 50% coverage (R2-A1 "Policy contract").

For a reference ``x`` in USD/L, bounds ``L ≤ U`` and eligible litres ``q``:
``payment = q × max(x − U, 0)``, ``collection = q × max(L − x, 0)``, ``net = payment − collection``.
At a boundary both are zero, and uncovered litres get no transfer.

The 22 quotes behind R40, their dates and their weights were never supplied (S01 ``P06_CHV_REPLAY`` is
``BLOCKED``). The quotes here are SYNTHETIC: built only so that the six highest and six lowest average
the published tail means. So the arithmetic of the corridor can be verified, and the *published
figures* can be checked against each other, but the published totals cannot be reproduced. The
comparison column says so.
"""

from __future__ import annotations

import decimal
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.policies.stabilize.contracts import Corridor, NonNeg, Positive, _Frozen
from bdpl.pricing.engine import CONTEXT

ZERO = Decimal(0)
MUSD = Decimal(1_000_000)


class ReportedCorridor(_Frozen):
    corridor_id: Ident
    corridor: Corridor
    net_musd: NonNeg  # published net financing at 100% coverage
    net_half_musd: NonNeg  # published at 50%
    payment_musd: Positive | None = None  # published gross flows, where given
    collection_musd: Positive | None = None
    payment_rounding: Positive = Decimal("0.5")  # half a unit of the last published digit
    collection_rounding: Positive = Decimal("0.05")


class CorridorBenchmark(_Frozen):
    benchmark_id: Ident
    title: str = Field(min_length=1)
    replay_target: Ident  # S01 target that gates an exact label
    quotes_usd_per_l: tuple[Positive, ...] = Field(min_length=2)  # in time order, equal weights (ASSUMED)
    quotes_evidence: EvidenceClass
    tail_n: int = Field(ge=1)
    annual_litres: Positive
    horizon_months: int = Field(ge=1)
    coverages: tuple[Positive, ...]
    corridors: tuple[ReportedCorridor, ...] = Field(min_length=1)
    reported_high_tail_mean: Positive
    reported_low_tail_mean: Positive
    source_ref: str = Field(min_length=1)

    @model_validator(mode="after")
    def _consistent(self) -> CorridorBenchmark:
        if 2 * self.tail_n > len(self.quotes_usd_per_l):
            raise ValueError("the two tails overlap")
        if self.quotes_evidence is not EvidenceClass.SYNTHETIC:
            raise ValueError("no observed R40 quotes are held: this fixture must be SYNTHETIC")
        if any(c > 1 for c in self.coverages):
            raise ValueError("coverage above 100%")
        return self


def flows(x: Decimal, q: Decimal, c: Corridor) -> tuple[Decimal, Decimal]:
    """(payment by the fund, collection by the fund) in USD."""
    return q * max(x - c.upper_usd_per_l, ZERO), q * max(c.lower_usd_per_l - x, ZERO)


def evaluate(b: CorridorBenchmark, gate: Any) -> dict[str, Any]:
    with decimal.localcontext(CONTEXT):
        return _evaluate(b, gate)


def _evaluate(b: CorridorBenchmark, gate: Any) -> dict[str, Any]:
    quotes = b.quotes_usd_per_l
    ordered = sorted(quotes)
    low, high = sum(ordered[:b.tail_n], ZERO) / b.tail_n, sum(ordered[-b.tail_n:], ZERO) / b.tail_n
    total = b.annual_litres * b.horizon_months / 12
    per_quote = total / len(quotes)
    third = lambda v: v.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    checks: list[dict[str, Any]] = []
    add = lambda cid, ok, detail: checks.append({"id": cid, "passed": bool(ok), "detail": detail})
    add("TAIL_MEANS", third(high) == third(b.reported_high_tail_mean) and third(low) == third(b.reported_low_tail_mean),
        f"six-quote tails {high:.6f} / {low:.6f}, published {b.reported_high_tail_mean} / {b.reported_low_tail_mean}")

    rows, identity, half = [], [], []
    for rc in b.corridors:
        c, full = rc.corridor, None
        for share in b.coverages:
            pay = coll = run = peak = clamp_side = ZERO
            for x in quotes:
                p, k = flows(x, per_quote * share, c)
                pay, coll, run = pay + p, coll + k, run + p - k
                peak = max(peak, run)
                clamp_side += per_quote * share * (x - min(c.upper_usd_per_l, max(c.lower_usd_per_l, x)))
                if p and k:
                    identity.append(f"{rc.corridor_id}: pays and collects at {x}")
            net = pay - coll
            if abs(net - clamp_side) > Decimal("1e-20"):
                identity.append(f"{rc.corridor_id} {share}: net {net} != reference minus protected {clamp_side}")
            full = net if share == 1 else full
            if full is not None and abs(net - share * full) > Decimal("1e-20"):
                half.append(f"{rc.corridor_id} {share}")
            reported = rc.net_musd if share == 1 else rc.net_half_musd if share == Decimal("0.5") else None
            rows.append({"corridor_id": rc.corridor_id, "lower": str(c.lower_usd_per_l), "upper": str(c.upper_usd_per_l),
                         "coverage": str(share), "payment_musd": f"{pay / MUSD:.3f}", "collection_musd": f"{coll / MUSD:.3f}",
                         "net_musd": f"{net / MUSD:.3f}", "peak_outlay_musd": f"{peak / MUSD:.3f}",
                         "published_net_musd": None if reported is None else str(reported),
                         "comparison": "NOT_COMPARABLE: synthetic quotes, published quotes not supplied"})
    edges = [flows(v, Decimal(1), rc.corridor) for rc in b.corridors
             for v in (rc.corridor.lower_usd_per_l, rc.corridor.upper_usd_per_l)]
    add("BOUNDARY_ZERO", all(p == 0 and k == 0 for p, k in edges), f"{len(edges)} bounds give no transfer")
    add("SETTLEMENT_IDENTITY", not identity, "net = Σ q (x − protected x); never pays and collects at once; "
        f"{identity or 'ok'}")
    add("COVERAGE_LINEAR", not half, f"half coverage is half the flow; {half or 'ok'}")
    add("PUBLISHED_HALF_COVERAGE", all(rc.net_half_musd * 2 == rc.net_musd for rc in b.corridors),
        "published 50% totals are exactly half the published 100% totals")

    published = []
    for rc in b.corridors:
        if rc.payment_musd is None or rc.collection_musd is None:
            published.append({"corridor_id": rc.corridor_id, "status": "GROSS_FLOWS_NOT_PUBLISHED"})
            continue
        implied = rc.payment_musd - rc.collection_musd
        slack = rc.payment_rounding + rc.collection_rounding
        published.append({"corridor_id": rc.corridor_id, "implied_net_musd": str(implied), "published_net_musd": str(rc.net_musd),
                          "difference_musd": str(implied - rc.net_musd),
                          "status": "WITHIN_ROUNDING" if abs(implied - rc.net_musd) <= slack else "INCONSISTENT",
                          "note": f"published gross flows carry ±{slack} of rounding; the difference stays open until the "
                                  "unrounded inputs are supplied"})
    exact = gate.exact
    return {
        "benchmark_id": b.benchmark_id, "title": b.title, "source_ref": b.source_ref,
        "label": gate.target.exact_label if exact else gate.target.proxy_label,
        "exact_replay": {"target_id": gate.target.target_id, "status": gate.completeness.status, "gaps": gate.gaps()},
        "quotes": [str(x) for x in quotes], "quotes_evidence": b.quotes_evidence.value,
        "tail_mean_high": str(high), "tail_mean_low": str(low), "total_litres": f"{total:.0f}",
        "status": "PASS" if all(c["passed"] for c in checks) else "FAIL", "checks": checks, "rows": rows,
        "published_consistency": published,
        "note": "Peak outlay depends on the order of the quotes, which is synthetic here. It is shown because net "
                "financing over the horizon is not the liquidity the fund needs on its worst day.",
    }


__all__ = ["CorridorBenchmark", "ReportedCorridor", "evaluate", "flows"]
