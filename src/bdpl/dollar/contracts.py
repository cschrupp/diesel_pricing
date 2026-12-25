"""Typed plan: how the fund is held, where its dollars come from, and how fast the central bank changes bolivianos into dollars."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.pricing.contracts import _Frozen
from bdpl.scenarios.contracts import Namespace, NonNeg, Pos, Prob, Seeds


class Holding(_Frozen):
    """One way to keep the fund. Bolivianos the fund receives wait at the central bank until they are changed into dollars."""

    holding_id: Ident
    title: str = Field(min_length=1)
    usd_share: Prob  # part of the fund that should be in dollars
    reserves_change: Annotated[float, Field(ge=-1, le=1)] = 0.0  # effect of the starting money on the bank's own dollars, as a share of its value: -1 they pay it, 0 none, 1 they receive it
    refill_musd_month: NonNeg | None = None  # most the bank changes in a month; None: no limit
    refill_in_shortage: bool = False  # also while the bank limits the dollars it sells to the importer
    lends_dollars: bool = True  # when the daily dollars run out, the fund sells its own to the importer
    keeps_musd: NonNeg = 0.0  # it stops selling here, to have dollars left for its own payments

    @model_validator(mode="after")
    def _check(self) -> Holding:
        if self.usd_share == 0 and (self.refill_musd_month is not None or self.refill_in_shortage or self.keeps_musd):
            raise ValueError(f"{self.holding_id}: a fund in bolivianos has no dollars to refill or keep")
        if self.refill_in_shortage and self.lends_dollars:
            raise ValueError(f"{self.holding_id}: the fund would pass the bank's dollars to the importer around the bank's own daily limit")
        return self


class Run(_Frozen):
    """Which holdings are run with which amounts, in every case."""

    policies: tuple[Ident, ...] = ()  # empty: the rules of the study

    holdings: tuple[Ident, ...] = Field(min_length=1)
    contributions_bob: tuple[Pos, ...] = Field(min_length=1)


class Surrounding(_Frozen):
    """The same comparison with one assumption about the country changed."""

    surrounding_id: Ident
    title: str = Field(min_length=1)
    comfort_musd: Pos | None = None  # the bank starts to limit dollars below this
    floor_musd: NonNeg | None = None
    opening_musd: Pos | None = None
    credit_used: Prob | None = None


class LongShortage(_Frozen):
    """Dollars leave the central bank for a long time, on ordinary paths; the exchange rate rises for good when it starts."""

    case_id: Ident
    title: str = Field(min_length=1)
    start: Annotated[int, Field(ge=1, le=30)]
    months: Annotated[int, Field(ge=1, le=36)]
    outflow_musd: Pos
    fx_rise: NonNeg


class Reverse(_Frozen):
    """One path per shock: nothing moves but the dollar and diesel, for good. For each rise of the dollar, the smallest rise of diesel that breaks the fund."""

    fx_levels: tuple[NonNeg, ...] = Field(min_length=2)
    diesel_levels: tuple[NonNeg, ...] = Field(min_length=1)
    onset_month: Annotated[int, Field(ge=1, le=36)]


class DollarPlan(_Frozen):
    schema_version: Annotated[int, Field(ge=1, le=1)] = 1
    plan_id: Ident
    title: str
    planning_plan: str  # accepted follow-up of S11: rules, cases, setting, limits
    crises_file: str  # the owner's crises, already seen
    seeds: Seeds
    namespace: Namespace
    paths: Annotated[int, Field(ge=10, le=5000)]
    policies: tuple[Ident, ...] = Field(min_length=1)
    reference: Ident  # the fund in bolivianos
    main: tuple[Ident, ...] = Field(min_length=1)  # the owner's design, once for each possible source of its dollars
    main_bob: Pos
    holdings: tuple[Holding, ...] = Field(min_length=2)
    runs: tuple[Run, ...] = Field(min_length=1)
    long_shortages: tuple[LongShortage, ...] = ()
    surroundings: tuple[Surrounding, ...] = ()
    surrounding_holdings: tuple[Ident, ...] = ()
    surrounding_cases: tuple[Ident, ...] = ()
    reverse: Reverse
    reverse_policies: tuple[Ident, ...] = Field(min_length=1)
    reverse_holdings: tuple[Ident, ...] = Field(min_length=1)
    evidence_class: EvidenceClass
    sources: dict[str, str]
    note: str = ""

    @model_validator(mode="after")
    def _check(self) -> DollarPlan:
        ids = [h.holding_id for h in self.holdings]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate holding")
        used = {x for r in self.runs for x in r.holdings} | {self.reference, *self.main, *self.surrounding_holdings, *self.reverse_holdings}
        if used - set(ids):
            raise ValueError(f"unknown holding {sorted(used - set(ids))}")
        if self.holding(self.reference).usd_share or self.holding(self.reference).reserves_change:
            raise ValueError("the reference is the fund in bolivianos already studied")
        if not any({self.reference, *self.main} <= set(r.holdings) and self.main_bob in r.contributions_bob for r in self.runs):
            raise ValueError("the reference and the main design must be run at the main amount")
        return self

    def holding(self, holding_id: str) -> Holding:
        return next(h for h in self.holdings if h.holding_id == holding_id)

    def jobs(self) -> list[tuple[str, str, float]]:
        """(policy, holding, amount), each once."""
        return list(dict.fromkeys((p, h, c) for r in self.runs for c in r.contributions_bob for h in r.holdings for p in (r.policies or self.policies)))


__all__ = ["DollarPlan", "Holding", "LongShortage", "Reverse", "Run", "Surrounding"]
