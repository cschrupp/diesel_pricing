# S05 — Decision calendar and baseline comparators

Status: **accepted with explicit residuals** (authorized 2026-12-19, "proceed with S05"; PR #13 merged by the owner 2026-12-19; see [ACCEPTANCE.md](ACCEPTANCE.md)).
Contract in [R2 SLICES.md §S05](../../design/R2/SLICES.md), R2 §5 (event time) and §6 (policy families P00–P03);
evaluations E27–E31 in the [consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv); decision D04 in the
[G0 record](../../design/G0/G0_REVIEW.md) (monthly ordinary price, 7-day notice candidate).

Story: an operator knows when an announced price changes and can replay a baseline rule from what was known at the
cutoff. Every price here is a research replay on synthetic quotes: not an official price, not the ANH calculation,
and no comparator is ranked or recommended.

## Run it

```sh
uv sync --locked
uv run pytest tests/unit/test_policies.py tests/qualification/test_s05_replay.py
uv run python -m bdpl replay run                    # experiments/s05/replay.json -> experiments/runs/s05/<run_id>/
uv run python -m bdpl replay run --dry-run          # full report on stdout, nothing written
uv run python -m bdpl replay tape experiments/s05/tapes/e30_trigger.json   # one tape, summary
uv run python experiments/s05/make_tapes.py         # regenerate the tapes (deterministic)
```

Exit codes: `0` ok, `1` an identity check failed, `2` invalid input (including a retroactive rule version),
`3` custody error (run already recorded).

## What it builds

| Piece | Where | Notes |
|---|---|---|
| Contracts | `src/bdpl/policies/contracts.py` | `ReplayTape`: calendar (Bolivian holidays, evidence class), benchmark and FX series specs, dated `Quote`s (`period`, `available_at` UTC, `vintage`), the common S02 cost template without the benchmark, the price in force at the start, and `PolicySpec`s. A `RuleVersion` is one fixed parameter set with `adopted_at` and `effective_from`; adoption on or after the effective day is rejected as retroactive. One value per parameter, so there is no grid to pick from. P03 windows are 7, 30, 60 or 90 quotes only. |
| Calendar | `calendar.py` | `MONTHLY`: effective on day 1 at 00:00 La Paz; nominal cutoff N calendar days earlier on real dates; weekend or holiday rolls `PRECEDING` (default) or `FOLLOWING`; information frozen at 12:00, notice published at 18:00 the same day; `notice_days` is the real count. Shorter than the minimum is `BLOCKED_NOTICE`. `TRIGGER_DAILY`: every business day, effective the next day. |
| Information set | `information.py` | Latest vintage per period released by the cutoff instant, for periods on or before the cutoff day. Rules get this object only, never the tape. |
| Decision contract | `rules.py` `decide(state, info, cfg)` | Pure. Order: notice, rule in force, data (window complete inside the lookback, newest quotes within the age limit), S02 price, then P01's trigger. Stale data: `HOLD_PRIOR` holds the price, logged, for at most `max_fallback_epochs` consecutive epochs, then `BLOCKED_DATA`; `BLOCK` blocks at once. The window is never widened. Each decision records the quotes it used (period, value, vintage, release time), the version digest and a content-derived `decision_id`. |
| Comparators | `rules.py`, `oracle.py` | **P01** ANH rule: 7-quote moving average with a ±5% trigger against the benchmark behind the price in force. Threshold inclusion, trigger basis, notice and FX averaging are versioned `ASSUMED` parameters. **P02** monthly full pass-through of the prior calendar month's mean, no cap. **P03** monthly mean of the last 7/30/60/90 quotes. **P00** oracle: same-day final-vintage benchmark and FX, labelled `ORACLE`, never a notice. |
| Pricing | `costing.py` | Every comparator and the oracle price through the accepted S02 service (`calculate_reference`) with the same template, so they differ only in what they may know. Rounding stays `ASSUMED` (half-up, 0.01). |
| Legal gate | `engine.py` | The S01 completeness of `P01_ANH_REPLAY` gates the label. An `EXACT` request while the target is `BLOCKED` is refused as a whole (`BLOCKED_LEGAL`, no decisions, no prices, gaps listed). A proxy run is labelled `ANH_PROXY`. |
| Reports and checks | `reports.py` | 10 identity checks recomputed from the recorded decisions (below). Dated notices with explanations, comparator summary with the gap to the oracle, and `retroactive_changes(old, new, published_by)`, the E31 audit that lists earlier notices a re-run would now change. |
| Run record | `runner.py`, `bdpl replay` | `report.json` (compact), `NOTICES.md`, `decisions.csv`, `daily.csv` and `SHA256SUMS` in a digest-named directory, never overwritten. The run ID covers the plan, tapes, S01 catalogue and code. |

Identity checks: `INFORMATION_BEFORE_CUTOFF`, `WINDOW_AS_DECLARED`, `STATISTIC_RECOMPUTES`, `CALENDAR_RULE`,
`VERSION_IN_FORCE`, `FALLBACK_BOUNDED`, `PRICE_CHAIN`, `SCHEDULE_FROM_NOTICES`, `EXACT_GATED`, `ORACLE_ISOLATED`.

## Acceptance mapping

| Eval | Requirement | Result in evidence run (see [EVIDENCE.md](EVIDENCE.md)) | Tests |
|---|---|---|---|
| E27 | Perturb future cost and FX: prior prices and notices unchanged | **PASS**: scaling every quote released after a cutoff by 1.5, plus a late doubled revision of every earlier period, leaves every earlier `decision_id` of P01, P02, P03-7 and P03-90 unchanged (and later ones change). The 15 Jan revision (v2, released 10 Feb) is absent from the 1 Feb decision and used from 1 Mar | `test_e27_*` |
| E28 | Leap February, holidays, cutoff, notice: actual day counts and approved notice rule | **PASS**: 1 Jan 2027 cutoff rolls from 25 Dec (Navidad) to 24 Dec; 1 Mar 2028 cutoff 23 Feb counts 29 February; 1 Apr 2028 rolls from Saturday 25 Mar to 24 Mar; P02's April window has all 21 February quotes including 29 Feb. A following-roll counter-example moves past Carnaval (28–29 Feb) to 1 Mar: 0 days' notice, blocked | `test_e28_*`, independent replay |
| E29 | Stale price/FX beyond limit: block exact decision or logged limited fallback | **PASS**: benchmark feed missing 10 Mar–30 Apr 2027. Monthly hold policy: one `FALLBACK_HOLD` (1 Apr), then `BLOCKED_DATA` (1 May). Block policy: `BLOCKED_DATA` both months. Daily P01: 3 holds, then 38 blocked evaluations until a full 7-quote window exists again (12 May). No price moves on stale data | `test_e29_*` |
| E30 | Trigger exactly ±5% and beyond; effective versions: approved dated rule, rounding and notice, not cap | **PASS** as a **proxy** only: the inclusive reading fires at exactly +5.00% (10 Feb) and −5.00% (3 Mar); the exclusive reading waits for +5.015% (11 Feb). Price passes through in full (18.86 → 20.43, no cap), effective next day, rounding assumed. Version V2 (adopted 10 Mar, effective 15 Apr) governs only cutoffs from 15 Apr. The `EXACT` request is `BLOCKED_LEGAL` with every S01 gap listed | `test_e30_*` |
| E31 | Change averaging window retrospectively; oracle: reject unapproved retroactive rule; oracle isolated | **PASS**: a version adopted after its effective date is rejected on load (exit 2); editing an applied version's window is reported by `retroactive_changes`; a prospective new version is not. Unfixed windows (45 quotes) and an oracle with a calendar are rejected. The oracle produces no decision or notice, and no rule module imports it | `test_e31_*`, `test_no_discretionary_parameter_grid` |

Independent oracle: `tests/qualification/s05_oracle.py` recomputes every epoch's cutoff, notice days, status, window
and price from the tape JSON without importing `bdpl`, for all 14 replayed policies.

## Questions for the reviewers (regulatory, temporal integrity)

1. **ANH trigger**: is the ±5% measured on the benchmark moving average, on the net price or on the pump price, and
   does exactly 5% trigger? Both readings are replayed; neither is asserted.
2. **ANH timing**: how many days after a trigger does a new price take effect, and is the trigger evaluated daily,
   on publication days of the benchmark, or on a fixed schedule? The proxy evaluates Bolivian business days and
   applies the next day.
3. **Cutoff and roll**: D04 proposes 7 days' notice. Should a weekend or holiday cutoff roll back (more notice, older
   data) or forward (fresher data, shorter notice)? The default rolls back.
4. **Holidays**: the calendar is the usual national list (`ASSUMPTION`). Which annual decree and which regional days
   apply, and do benchmark quotes on US holidays matter?
5. **Stale limits**: how old may the newest benchmark or FX quote be at a cutoff, and how many consecutive epochs may
   a price be held before the rule must block or escalate?
6. **FX**: DS 5741 reportedly averages seven official rates and DS 5764 reportedly drops the averaging. Which applies
   from which date?

See [EVIDENCE.md](EVIDENCE.md) and [CHECKPOINT.md](CHECKPOINT.md).
