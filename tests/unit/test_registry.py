"""E02: duplicate policy IDs are rejected, never silently collapsed."""

import pytest
from pydantic import ValidationError

from bdpl.baseline.registry import LEGACY_V01, DuplicatePolicyError, PolicyRegistry, PolicySpec, duplicates

V01_POLICIES = ("instant_benchmark", "pass_through", "moving_average", "fixed_cap", "adaptive",
                "anchor_adaptive", "risk_guard", "risk_guard", "tax_holiday")


def test_register_duplicate_rejected():
    reg = PolicyRegistry([PolicySpec(id="fixed_cap", label="a")])
    with pytest.raises(DuplicatePolicyError, match="fixed_cap"):
        reg.register(PolicySpec(id="fixed_cap", label="b"))
    assert reg["fixed_cap"].label == "a" and len(reg) == 1


def test_v01_tuple_rejected_by_successor_registry():
    labels = {s.id: s.label for s in LEGACY_V01.values()}
    with pytest.raises(DuplicatePolicyError, match="risk_guard"):
        PolicyRegistry.from_ids(V01_POLICIES, labels)


def test_legacy_registry_is_the_eight_unique_policies():
    assert len(LEGACY_V01) == 8
    assert list(LEGACY_V01) == list(dict.fromkeys(V01_POLICIES))


def test_duplicates_helper():
    assert duplicates(V01_POLICIES) == ["risk_guard"]
    assert duplicates(["a", "b", "a", "a", "b"]) == ["a", "b"]
    assert duplicates([]) == []


@pytest.mark.parametrize("bad", ["", "Risk", "1abc", "a-b", "a" * 65])
def test_invalid_ids_rejected(bad):
    with pytest.raises(ValidationError):
        PolicySpec(id=bad, label="x")


def test_registry_is_read_only_mapping():
    with pytest.raises(TypeError):
        LEGACY_V01["x"] = PolicySpec(id="x", label="x")  # type: ignore[index]
