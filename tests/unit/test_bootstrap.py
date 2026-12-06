"""Scaffold smoke tests; not R2 qualification evidence."""

import json

import pytest
from pydantic import ValidationError

from bdpl.__main__ import main
from bdpl.status import ProjectStatus


def test_initialization_does_not_authorize_implementation():
    status = ProjectStatus()
    assert status.gate == "G0_PENDING"
    assert status.implementation_authorized is False


def test_authorization_cannot_be_set_in_bootstrap_model():
    with pytest.raises(ValidationError):
        ProjectStatus(implementation_authorized=True)


def test_unknown_metadata_rejected():
    with pytest.raises(ValidationError):
        ProjectStatus(unknown_field="unexpected")


def test_status_cli(capsys):
    main()
    assert json.loads(capsys.readouterr().out) == ProjectStatus().model_dump()
