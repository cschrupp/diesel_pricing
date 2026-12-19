"""Machine-readable gate status; not a scientific domain contract."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from bdpl import __version__


class ProjectStatus(BaseModel):
    """Current design gate. G0 accepted R2 + R2-A1 on 2026-12-19 and authorized S00 only."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    project: Literal["BDPL"] = "BDPL"
    version: Literal["0.0.0"] = __version__
    design: Literal["R2+R2-A1"] = "R2+R2-A1"
    gate: Literal["G0_ACCEPTED"] = "G0_ACCEPTED"
    authorized_slices: tuple[Literal["S00"], ...] = ("S00",)
    policy_use_authorized: Literal[False] = False
