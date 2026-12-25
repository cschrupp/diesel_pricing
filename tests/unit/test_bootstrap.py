"""Gate status smoke tests; not R2 qualification evidence."""

import json

import pytest
from pydantic import ValidationError

from bdpl.__main__ import main
from bdpl.status import ProjectStatus


def test_owner_authorized_s00_to_s11_and_s13_only():
    status = ProjectStatus()
    assert status.gate == "G0_ACCEPTED"
    assert status.authorized_slices == ("S00", "S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S08-GEO", "S09", "S10", "S11", "S13")
    assert status.policy_use_authorized is False


@pytest.mark.parametrize(
    "override",
    [{"policy_use_authorized": True}, {"authorized_slices": ("S00", "S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S08-GEO", "S09", "S10", "S11", "S12", "S13")}, {"gate": "G1_PASS"}],
)
def test_authorization_cannot_be_widened_in_model(override):
    with pytest.raises(ValidationError):
        ProjectStatus(**override)


def test_unknown_metadata_rejected():
    with pytest.raises(ValidationError):
        ProjectStatus(unknown_field="unexpected")


@pytest.mark.parametrize("argv", [[], ["status"]])
def test_status_cli(argv, capsys):
    assert main(argv) == 0
    assert json.loads(capsys.readouterr().out) == ProjectStatus().model_dump(mode="json")
