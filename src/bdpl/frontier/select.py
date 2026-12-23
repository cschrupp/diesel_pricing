"""E61, E62: limits first, then the frontier. No weights and no hidden score."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

DIMENSIONS = ("unserved_share", "big_rises", "largest_rise", "average_price", "contribution")  # all better when smaller


@dataclass(frozen=True)
class Candidate:
    name: str
    values: tuple[float, ...]
    valid: bool = True


def dominates(a: Sequence[float], b: Sequence[float], eps: Sequence[float]) -> bool:
    """``a`` is nowhere worse than ``b``, and better by more than the tolerance somewhere."""
    return all(x <= y for x, y in zip(a, b)) and any(y - x > e for x, y, e in zip(a, b, eps))


def frontier(cands: Sequence[Candidate], eps: Sequence[float]) -> dict[str, Any]:
    """Valid candidates nobody dominates. Equal ones are kept once, with their twins named."""
    if any(len(c.values) != len(eps) for c in cands):
        raise ValueError("every candidate needs one value per tolerance")
    seen: dict[tuple[float, ...], str] = {}
    twins: dict[str, list[str]] = {}
    kept = []
    for c in cands:
        if not c.valid:
            continue
        if c.values in seen:
            twins.setdefault(seen[c.values], []).append(c.name)
            continue
        seen[c.values] = c.name
        kept.append(c)
    beaten = {c.name: next((o.name for o in kept if o is not c and dominates(o.values, c.values, eps)), None) for c in kept}
    return {"nondominated": [c.name for c in kept if beaten[c.name] is None], "dominated_by": {k: v for k, v in beaten.items() if v},
            "same_as": twins, "invalid": [c.name for c in cands if not c.valid]}


def smallest_passing(amounts: Sequence[float], passed: Sequence[bool]) -> float | None:
    """The smallest tested amount from which every larger tested amount passes too."""
    best = None
    for x, ok in sorted(zip(amounts, passed), reverse=True):
        if not ok:
            break
        best = x
    return best


def order_by(cands: Sequence[Candidate], keys: Sequence[int], eps: Sequence[float]) -> list[str]:
    """Lexicographic: at each step keep those within tolerance of the best. The survivors, not a score."""
    left = list(cands)
    for k in keys:
        low = min(c.values[k] for c in left)
        left = [c for c in left if c.values[k] <= low + eps[k]]
    return [c.name for c in left]


__all__ = ["Candidate", "DIMENSIONS", "dominates", "frontier", "order_by", "smallest_passing"]
