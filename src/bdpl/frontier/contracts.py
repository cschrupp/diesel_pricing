"""S11 typed contracts: policies, settings, worlds, limits and the frozen plan.

Design: R2 §4.3 (fund), §9.1 and §9.1a (feasibility before ranking, no hidden score), §10.1, SLICES.md §S11,
E61-E65 and CHV-08. Owner's rule (2026-12-23): one fund, one starting contribution, no later treasury loan and no
payment approvals; the amount is an output, and a fund that breaks must be explained.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.policies.stabilize.contracts import ControllerSpec
from bdpl.pricing.contracts import _Frozen
from bdpl.scenarios.contracts import Namespace, NonNeg, Pos, Prob, Seeds


class Valve(_Frozen):
    """The cap gives way when the fund is low: price up to cost plus a published surcharge, never more."""

    floor_bob: Pos  # the plan may not end the month below this; it is the money kept for paying bills
    surcharge_max: NonNeg  # BOB/L above the cost known at the decision
    step_max: Pos | None = None  # largest rise each time it opens; None: as much as cost plus surcharge
    notice_days: Annotated[int, Field(ge=1, le=20)] | None = None  # also between monthly dates, after this notice; None: monthly only


class Policy(_Frozen):
    policy_id: Ident
    title: str = Field(min_length=1)
    controller: ControllerSpec
    average_months: Annotated[int, Field(ge=1, le=12)] = 1  # the price follows the mean of the last known costs
    coverage: Annotated[float, Field(gt=0, le=1)] = 1.0  # share of the litres the corridor protects (R2-A1); one blended pump price
    valve: Valve | None = None

    @model_validator(mode="after")
    def _supported(self) -> Policy:
        c = self.controller
        if c.every_n_months != 1 or c.wind_down_from:
            raise ValueError(f"{self.policy_id}: only monthly rules without a wind-down")
        if self.average_months > 1 and c.corridor:
            raise ValueError(f"{self.policy_id}: a corridor and an averaged cost are two different references")
        if self.coverage < 1 and not c.corridor:
            raise ValueError(f"{self.policy_id}: coverage belongs to a corridor")
        return self


class Setting(_Frozen):
    """What surrounds the fund. Every number is a proposal the owner can change."""

    need_l_per_day: Pos  # national need at the starting price
    home_l_per_day: NonNeg  # refined at home: sold first, outside the fund
    elasticity: NonNeg  # demand = need x (price / starting price)^-elasticity
    credit_limit_usd: Pos
    credit_used: Prob  # share of the line in use in normal times, and on the first day
    credit_term_days: Annotated[int, Field(ge=1, le=365)] = 120
    halt_when_overdue: bool = True
    stock_days: Annotated[int, Field(ge=1, le=120)] = 10
    fund_usd_share: Prob = 0.0  # part of the fund held in dollars


class Variant(_Frozen):
    variant_id: Ident
    title: str = Field(min_length=1)
    change: dict[str, float | int | bool] = {}


class World(_Frozen):
    """One set of paths: an S08 condition, with or without a crisis of S08-GEO on top."""

    world_id: Ident
    title: str = Field(min_length=1)
    condition: Ident
    overlay: Ident = "ORDINARY"
    role: Literal["ORDINARY", "MODEL", "CRISIS"]
    accepted_paths: bool = False  # draw the paths of the accepted S08 follow-up instead of new ones; said in the report


class Limits(_Frozen):
    """Fixed before the evaluation run. Candidate research limits (D05), not approved policy."""

    broken_share_max: Prob  # upper confidence bound of the share of paths with a missed payment
    looser: tuple[Prob, ...]  # shown beside it
    served_min: Prob  # mean share of all litres served on ordinary paths
    extra_unserved_max: Prob  # against the best rule in the same world


class Epsilon(_Frozen):
    """Smallest difference that counts when two rules are compared."""

    unserved_share: NonNeg
    big_rises: NonNeg
    largest_rise: NonNeg
    average_price: NonNeg
    contribution: NonNeg


class Reverse(_Frozen):
    levels: tuple[NonNeg, ...] = Field(min_length=2)  # lasting rise of the diesel price
    fx_levels: tuple[NonNeg, ...] = Field(min_length=2)
    months: tuple[Annotated[int, Field(ge=1, le=36)], ...] = Field(min_length=1)
    onset_month: Annotated[int, Field(ge=1, le=36)]


class FrontierPlan(_Frozen):
    schema_version: Literal[1] = 1
    plan_id: Ident
    title: str
    risk_plan: str
    fx_plan: str  # S08 follow-up with the observed exchange rate
    geo_plan: str
    seeds: Seeds
    namespace: Namespace
    months: Annotated[int, Field(ge=6, le=60)]
    batch: Annotated[int, Field(ge=10)]
    paths: Annotated[int, Field(ge=10)]
    paths_side: Annotated[int, Field(ge=10)]  # model families, crises and variants
    confidence: Prob
    material_bob: Pos
    big_rise_bob: Pos  # a rise within one month above this counts as a sharp jump
    setting: Setting
    evidence_class: EvidenceClass
    source_ref: str
    base_target_bob: Pos  # the reserve target is the larger of this and the contribution
    contributions_bob: tuple[NonNeg, ...] = Field(min_length=2)
    contributions_side_bob: tuple[NonNeg, ...] = Field(min_length=1)  # model families, crises and variants
    contributions_break_bob: tuple[NonNeg, ...] = Field(min_length=1)  # where a break is studied against the bottomless fund
    onset_months: tuple[Annotated[int, Field(ge=1)], ...]
    crisis_months: Annotated[int, Field(ge=1)]
    policies: tuple[Policy, ...] = Field(min_length=2)
    comparator: Ident
    worlds: tuple[World, ...] = Field(min_length=1)
    variants: tuple[Variant, ...]
    limits: Limits
    epsilon: Epsilon
    reverse: Reverse
    story_policies: tuple[Ident, ...]
    story_bob: Pos
    note: str = ""

    @model_validator(mode="after")
    def _check(self) -> FrontierPlan:
        for what, ids in (("policy", [p.policy_id for p in self.policies]), ("world", [w.world_id for w in self.worlds]),
                          ("variant", [v.variant_id for v in self.variants])):
            if len(set(ids)) != len(ids):
                raise ValueError(f"duplicate {what}")
        if self.comparator not in {p.policy_id for p in self.policies}:
            raise ValueError("the comparator is not a policy of the plan")
        if [w.role for w in self.worlds].count("ORDINARY") != 1 or self.worlds[0].role != "ORDINARY":
            raise ValueError("the first world, and only it, is the ordinary one")
        if list(self.contributions_bob) != sorted(set(self.contributions_bob)):
            raise ValueError("contributions must rise")
        if not set(self.contributions_side_bob) <= set(self.contributions_bob) or not set(self.contributions_break_bob) <= set(self.contributions_side_bob):
            raise ValueError("side and break contributions must come from the main list")
        if self.paths % self.batch or self.paths_side % self.batch or self.paths_side > self.paths:
            raise ValueError("path counts must be whole batches, and the side runs no larger than the main one")
        for v in self.variants:
            self.setting_of(v.variant_id)
        if max(self.onset_months) + self.crisis_months > self.months:
            raise ValueError("a crisis would run past the end")
        return self

    def setting_of(self, variant_id: str | None) -> Setting:
        if variant_id is None:
            return self.setting
        v = next(x for x in self.variants if x.variant_id == variant_id)
        return Setting.model_validate(self.setting.model_dump() | v.change)

    def policy(self, policy_id: str) -> Policy:
        return next(p for p in self.policies if p.policy_id == policy_id)


__all__ = ["Epsilon", "FrontierPlan", "Limits", "Policy", "Reverse", "Setting", "Valve", "Variant", "World"]
