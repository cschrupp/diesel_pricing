"""Typed plan: today's price rule against the fund's two rules, under four readings of the dollar shortage."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.pricing.contracts import _Frozen
from bdpl.scenarios.contracts import NonNeg, Pos, Prob, Seeds
from bdpl.today.link import Link


class Rule(_Frozen):
    rule_id: Ident
    title: str = Field(min_length=1)
    policy: Ident | None = None  # a rule of the planning study; None: today's rule
    contribution_bob: NonNeg = 0
    quotations: Annotated[int, Field(ge=1, le=120)] = 7
    band: Prob = 0.05
    follows_rate: bool = False

    @model_validator(mode="after")
    def _check(self) -> Rule:
        if (self.policy is None) != (self.contribution_bob == 0):
            raise ValueError(f"{self.rule_id}: today's rule has no fund, and the others need one")
        return self


class Case(_Frozen):
    case_id: Ident
    title: str = Field(min_length=1)
    condition: Ident = "BASE"
    overlay: Ident = "ORDINARY"
    kind: Literal["PATHS", "REAL_HISTORY", "CRISES"] = "PATHS"  # CRISES: every crisis of the owner's form
    diesel_start: Pos | None = None  # another starting price, USD/L; the path keeps its shape
    fx_start: Pos | None = None


class Worth(_Frozen):
    """What a fund must do, against today's rule, to be called useful. Fixed before the run."""

    fewer_rises: Prob  # at least this share of the sharp rises disappears
    narrower_budget: NonNeg  # the 80% range of a budget error narrows by at least this
    months: Annotated[int, Field(ge=1, le=12)]
    extra_unserved_max: Prob  # diesel not served, against today's rule


class TodayPlan(_Frozen):
    schema_version: Literal[1] = 1
    plan_id: Ident
    title: str
    base_plan: str
    crises: str
    daily_prices: str
    past_dollars: str
    seeds: Seeds
    paths: Annotated[int, Field(ge=20, le=5000)]
    batch: Annotated[int, Field(ge=20)]
    valve_every_days: Annotated[int, Field(ge=1, le=31)]
    rules: tuple[Rule, ...] = Field(min_length=2)
    comparator: Ident
    links: tuple[Link, ...] = Field(min_length=1)
    main_link: Ident
    cases: tuple[Case, ...] = Field(min_length=1)
    horizons: tuple[Annotated[int, Field(ge=1, le=12)], ...]
    broken_share_max: Prob
    worth: Worth
    evidence_class: EvidenceClass
    sources: dict[str, str]
    note: str = ""

    @model_validator(mode="after")
    def _check(self) -> TodayPlan:
        for what, ids in (("rule", [r.rule_id for r in self.rules]), ("link", [x.link_id for x in self.links]), ("case", [c.case_id for c in self.cases])):
            if len(set(ids)) != len(ids):
                raise ValueError(f"duplicate {what}")
        if next((r.policy for r in self.rules if r.rule_id == self.comparator), "missing") is not None:
            raise ValueError("the comparator must be a rule without a fund")
        if self.main_link not in {x.link_id for x in self.links}:
            raise ValueError("unknown main link")
        if self.paths % self.batch:
            raise ValueError("paths must be whole batches")
        c = self.cases[0]
        if c.kind != "PATHS" or c.overlay != "ORDINARY" or c.diesel_start or c.fx_start:
            raise ValueError("the first case is the ordinary one")
        return self


__all__ = ["Case", "Rule", "TodayPlan", "Worth"]
