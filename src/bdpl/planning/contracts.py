"""Typed plan of the S11 follow-up: can a producer plan around the price, and do a recession or the borders change the rule?"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.frontier.contracts import Limits, Policy, Setting
from bdpl.pricing.contracts import _Frozen
from bdpl.scenarios.contracts import Namespace, NonNeg, Pos, Prob, Seeds


class Contraction(_Frozen):
    """The country needs less diesel for a while, whatever the price."""

    drop: Prob
    months: Annotated[int, Field(ge=1, le=36)]
    recovery_months: Annotated[int, Field(ge=0, le=36)]  # back to usual in equal steps


class Border(_Frozen):
    """Outflow = slope x (gap - threshold), at most ``most``. Gap: how far the pump price is below the neighbours', as a share of theirs."""

    neighbour_usd_per_l: Pos  # on the first day
    follows: Prob  # part of each change of world diesel (USD/L) that reaches the neighbours' pump price
    threshold: Prob
    slope: NonNeg
    most: Prob  # share of the national need


class Case(_Frozen):
    case_id: Ident
    title: str = Field(min_length=1)
    condition: Ident = "BASE"
    overlay: Ident = "ORDINARY"
    contraction: Contraction | None = None
    border: Border | None = None


Criterion = Literal["SHORTAGES", "PLANNING", "PRICE", "JUMPS"]


class Rank(_Frozen):
    """Smallest differences that count when two rules are compared."""

    unserved_share: NonNeg
    range_80: NonNeg  # width of the 80% range of the forecast error, share of the forecast
    average_price: NonNeg
    big_rises: NonNeg


class PlanningPlan(_Frozen):
    schema_version: Literal[1] = 1
    plan_id: Ident
    title: str
    base_plan: str  # the accepted S11 plan: inputs, crises, reserves
    seeds: Seeds
    namespace: Namespace
    paths: Annotated[int, Field(ge=10, le=5000)]
    setting: Setting
    contributions_bob: tuple[Pos, ...] = Field(min_length=1)
    policies: tuple[Policy, ...] = Field(min_length=2)
    suggested: Ident  # what S11 pointed to
    suggested_bob: Pos
    cases: tuple[Case, ...] = Field(min_length=1)
    horizons: tuple[Annotated[int, Field(ge=1, le=12)], ...]
    main_horizon: Annotated[int, Field(ge=1, le=12)]
    limits: Limits
    rank: Rank
    orders: dict[Ident, tuple[Criterion, ...]] = Field(min_length=1)  # every order is shown; none is the right one
    unseen_border: Ident  # the case whose border is on in every unseen crisis
    evidence_class: EvidenceClass
    sources: dict[str, str]
    note: str = ""

    @model_validator(mode="after")
    def _check(self) -> PlanningPlan:
        for what, ids in (("policy", [p.policy_id for p in self.policies]), ("case", [c.case_id for c in self.cases])):
            if len(set(ids)) != len(ids):
                raise ValueError(f"duplicate {what}")
        if self.suggested not in {p.policy_id for p in self.policies} or self.suggested_bob not in self.contributions_bob:
            raise ValueError("the suggested rule and amount must be in the plan")
        if next((c.border for c in self.cases if c.case_id == self.unseen_border), None) is None:
            raise ValueError("unseen_border must name a case with a border")
        if self.main_horizon not in self.horizons:
            raise ValueError("the main horizon must be one of the horizons")
        c = self.cases[0]
        if c.overlay != "ORDINARY" or c.contraction or c.border:
            raise ValueError("the first case is the ordinary one")
        if self.setting.fund_usd_share:
            raise ValueError("this simulator holds the fund in bolivianos only")
        return self

    def policy(self, policy_id: str) -> Policy:
        return next(p for p in self.policies if p.policy_id == policy_id)


__all__ = ["Border", "Case", "Contraction", "PlanningPlan", "Rank"]
