"""Policy registry that rejects duplicate IDs instead of silently collapsing them (E02).

v0.1 declared ``risk_guard`` twice in ``engine.POLICIES``; the dashboard's dict
comprehension then collapsed the duplicate (audit finding A01). This registry
makes that class of mistake a hard error.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

PolicyId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$", max_length=64)]


class DuplicatePolicyError(ValueError):
    """A policy ID was registered more than once."""


class PolicySpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    id: PolicyId
    label: str


class PolicyRegistry(Mapping[str, PolicySpec]):
    """Ordered, append-only mapping of unique policy IDs."""

    def __init__(self, specs: Iterable[PolicySpec] = ()) -> None:
        self._specs: dict[str, PolicySpec] = {}
        for spec in specs:
            self.register(spec)

    def register(self, spec: PolicySpec) -> None:
        if spec.id in self._specs:
            raise DuplicatePolicyError(f"duplicate policy id: {spec.id!r}")
        self._specs[spec.id] = spec

    @classmethod
    def from_ids(cls, ids: Iterable[str], labels: Mapping[str, str]) -> PolicyRegistry:
        return cls(PolicySpec(id=i, label=labels[i]) for i in ids)

    def __getitem__(self, key: str) -> PolicySpec:
        return self._specs[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._specs)

    def __len__(self) -> int:
        return len(self._specs)


def duplicates(ids: Iterable[str]) -> list[str]:
    """IDs that occur more than once, in first-repeat order."""
    seen: set[str] = set()
    dup: list[str] = []
    for i in ids:
        if i in seen and i not in dup:
            dup.append(i)
        seen.add(i)
    return dup


# The eight unique v0.1 policies, as labelled by the v0.1 dashboard (app.LABELS).
LEGACY_V01 = PolicyRegistry(
    PolicySpec(id=i, label=label)
    for i, label in (
        ("instant_benchmark", "Instant full-cost benchmark (oracle)"),
        ("pass_through", "Monthly pass-through (lagged)"),
        ("moving_average", "3-month moving average"),
        ("fixed_cap", "Fixed cap + levy"),
        ("adaptive", "Adaptive cap + levy"),
        ("anchor_adaptive", "Long-term anchor + adaptive cap"),
        ("risk_guard", "Stress-buffer reserve guard"),
        ("tax_holiday", "12-month VAT holiday"),
    )
)
