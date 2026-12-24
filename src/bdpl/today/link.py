"""How many dollars a day the importer can buy, as a function of the central bank's liquid reserves, checked against 2022 to 2025."""

from __future__ import annotations

from typing import Any

import numpy as np
from pydantic import Field, model_validator

from bdpl.data.contracts import Ident
from bdpl.pricing.contracts import _Frozen
from bdpl.scenarios.contracts import NonNeg, Pos


class Link(_Frozen):
    link_id: Ident
    title: str = Field(min_length=1)
    binds: bool = True  # False: dollars can always be bought at the market rate
    comfort_musd: NonNeg = 400  # no limit at or above this
    floor_musd: NonNeg = 50
    full_usd: Pos = 12e6  # a day, just below comfort
    least_usd: NonNeg = 0  # a day, however low the reserves
    most_usd: Pos | None = None  # a day, however high

    @model_validator(mode="after")
    def _check(self) -> Link:
        if self.floor_musd >= self.comfort_musd:
            raise ValueError(f"{self.link_id}: the floor must be below the level where the limit starts")
        return self

    def limit(self, level: np.ndarray) -> np.ndarray:
        """USD a day."""
        if not self.binds:
            return np.full(np.shape(level), np.inf)
        part = np.clip((level - self.floor_musd) / (self.comfort_musd - self.floor_musd), 0, 1)
        x = np.maximum(np.where(level >= self.comfort_musd, np.inf, np.round(self.full_usd * part)), self.least_usd)
        return x if self.most_usd is None else np.minimum(x, self.most_usd)


def score(link: Link, periods: list[dict[str, Any]], need_l_per_day: float) -> list[dict[str, Any]]:
    """Dollars a day the link allows in each past period against the dollars Bolivia spent on imported diesel."""
    out = []
    for x in periods:
        wanted = need_l_per_day * x["landed_usd_per_l"]
        got = float(np.minimum(link.limit(np.array(x["reserves_musd"], dtype=float)), wanted).mean())
        out.append({"link": link.link_id, "period": x["period"], "used_to_fit": x["used_to_fit"], "observed_usd_day": x["spent_usd_day"], "predicted_usd_day": got,
                    "error": got / x["spent_usd_day"] - 1})
    return out


__all__ = ["Link", "score"]
