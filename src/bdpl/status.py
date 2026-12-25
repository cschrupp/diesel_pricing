"""Machine-readable gate status; not a scientific domain contract."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from bdpl import __version__


class ProjectStatus(BaseModel):
    """Current design gate. G0 accepted R2 + R2-A1 on 2026-12-19; the owner authorized S00, then S01, then S02, then S03, then S04, then S05 (2026-12-19), then S06, S07, S08, S08-GEO, S09 and S10 (2026-12-22), then S11 (2026-12-23), then S13 (2026-12-24). S12 is optional and not authorized."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    project: Literal["BDPL"] = "BDPL"
    version: Literal["0.0.0"] = __version__
    design: Literal["R2+R2-A1"] = "R2+R2-A1"
    gate: Literal["G0_ACCEPTED"] = "G0_ACCEPTED"
    authorized_slices: tuple[Literal["S00", "S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S08-GEO", "S09", "S10", "S11", "S13"], ...] = (
        "S00", "S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S08-GEO", "S09", "S10", "S11", "S13")
    policy_use_authorized: Literal[False] = False
