"""Typed plan. Futures, cases, readings of the dollar limit and the limits of what counts as useful all come from the study of today's rule."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from bdpl.data.contracts import EvidenceClass, Ident
from bdpl.pricing.contracts import _Frozen
from bdpl.today.contracts import Rule


class Fund(_Frozen):
    """A fund's rule of the study of today's rule, held as in the study of the fund in dollars."""

    rule_id: Ident
    title: str = Field(min_length=1)
    like: Ident  # the rule of the study of today's rule: price rule and amount
    holding: Ident  # of the study of the fund in dollars


class Plan(_Frozen):
    schema_version: Literal[1] = 1
    plan_id: Ident
    title: str
    today_plan: str
    dollar_plan: str
    recorded: str  # report of the study of today's rule: its own rows must come out again
    funds: tuple[Fund, ...] = Field(min_length=2)
    pairs: tuple[tuple[Ident, Ident], ...] = Field(min_length=1)  # (in bolivianos, in dollars)
    evidence_class: EvidenceClass
    note: str = ""

    @model_validator(mode="after")
    def _check(self) -> Plan:
        ids = [f.rule_id for f in self.funds]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate fund")
        like = {f.rule_id: f.like for f in self.funds}
        for a, b in self.pairs:
            if not {a, b} <= set(ids) or like[a] != like[b]:
                raise ValueError(f"{a} and {b}: a pair is one price rule held in two ways")
        return self


class HeldRule(Rule):
    holding: Ident


__all__ = ["Fund", "HeldRule", "Plan"]
