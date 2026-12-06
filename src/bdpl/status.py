"""Bootstrap metadata only; not a scientific domain contract."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from bdpl import __version__


class ProjectStatus(BaseModel):
    """Machine-readable design gate; initialization does not authorize slices."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    project: Literal["BDPL"] = "BDPL"
    version: Literal["0.0.0"] = __version__
    design: Literal["R2"] = "R2"
    gate: Literal["G0_PENDING"] = "G0_PENDING"
    implementation_authorized: Literal[False] = False
