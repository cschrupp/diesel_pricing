"""R2 §6.1: the anchor decomposition ``A = w_h H + w_f F + w_m M`` and how well each term described later prices.

H is the median of the last 6, 12 or 24 known months. F is the forward term. M is a model centre
at a long horizon. A missing term is never replaced by reweighting: the declared fallback applies
and is recorded.
"""

from __future__ import annotations

import decimal
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from statistics import median
from typing import Any

from bdpl.data.contracts import Observation, Series
from bdpl.forecasts.contracts import AnchorSpec, Basis, ForecastSpec, ForwardCurve, ModelTerm
from bdpl.forecasts.curves import ForwardTerm, forward_term
from bdpl.forecasts.models import forecast
from bdpl.forecasts.scoring import mean, quantile
from bdpl.forecasts.vintage import history, released
from bdpl.pricing.engine import CONTEXT

QUANTUM = Decimal("0.0000000001")  # USD/L, as in S06


def dec(v: float) -> Decimal:
    return Decimal(repr(v)).quantize(QUANTUM)


@dataclass(frozen=True)
class AnchorStep:
    status: str  # ANCHORED | HISTORY_FALLBACK | NO_ANCHOR
    known: Decimal  # latest known month, USD/L
    history: Decimal | None
    model: Decimal | None
    forward: ForwardTerm | None
    anchor: Decimal | None
    priced: Decimal  # reference the published target uses
    reasons: tuple[str, ...]


def anchor_step(spec: AnchorSpec, y: Sequence[float], *, lam: float, curve: ForwardCurve | None, basis: Basis | None,
                cutoff: datetime, effective_from: date) -> AnchorStep:
    known = dec(y[-1])
    reasons: list[str] = []
    h = m = f = None
    if spec.history_months is not None:
        if len(y) >= spec.history_months:
            h = dec(median(y[-spec.history_months:]))
        else:
            reasons.append(f"history: {len(y)} months known, {spec.history_months} needed")
    if spec.model is not None:
        if len(y) >= spec.model.horizon + 14:
            m = dec(forecast(y, spec.model.horizon, spec.model.model, lam).centre)
        else:
            reasons.append(f"model: {len(y)} months are too few")
    if spec.forward is not None:
        f = forward_term(curve, basis, spec.forward, cutoff=cutoff, effective_from=effective_from)
        reasons += f.reasons
    terms = [(spec.w_history, h), (spec.w_model, m), (spec.w_forward, f and f.usd_per_l)]
    with decimal.localcontext(CONTEXT):
        if all(v is not None for w, v in terms if w):
            status, a = "ANCHORED", sum((w * v for w, v in terms if w), Decimal(0))
        elif spec.fallback == "HISTORY_ONLY" and h is not None:
            status, a = "HISTORY_FALLBACK", h
        else:
            return AnchorStep("NO_ANCHOR", known, h, m, f, None, known, tuple(reasons))
        priced = ((1 - spec.blend) * known + spec.blend * a).quantize(QUANTUM)
    return AnchorStep(status, known, h, m, f, a.quantize(QUANTUM), priced, tuple(reasons))


def decomposition(observations: Sequence[Observation], series: Series, spec: ForecastSpec, *,
                  months: Sequence[int], model: ModelTerm, targets: Sequence[int]) -> dict[str, Any]:
    """Each anchor term at every origin against the mean of the next K months. The last price is the yardstick."""
    final = history(observations, series, max(o.available_at for o in observations))
    y = final.values
    rows = []
    for i in range(spec.min_train - 1, len(y) - 1):
        seen = history(observations, series, released(final.months[i], spec.release)).values
        f = forecast(seen, model.horizon, model.model, spec.ew_lambda)
        row = {"origin": final.months[i].isoformat(), "SPOT": seen[-1],
               **{f"H{k}": median(seen[-k:]) for k in months}, "MODEL": f.centre,
               "MODEL_Q10": quantile(f.ensemble, 0.1), "MODEL_Q90": quantile(f.ensemble, 0.9)}
        rows.append(row | {f"next_{k}": mean(y[i + 1:i + 1 + k]) if i + k < len(y) else None for k in targets})
    names = ["SPOT", *(f"H{k}" for k in months), "MODEL"]
    scores = {}
    for k in targets:
        done = [r for r in rows if r[f"next_{k}"] is not None]
        scores[str(k)] = {n: {"n": len(done), "mae": mean([abs(r[n] - r[f"next_{k}"]) for r in done]),
                              "bias": mean([r[n] - r[f"next_{k}"] for r in done])} for n in names}
    return {"model": model.model_dump(mode="json"), "targets_months": list(targets), "scores": scores, "rows": rows}
