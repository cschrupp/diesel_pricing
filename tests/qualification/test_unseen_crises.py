"""The owner's crises: the form is the recorded one, the rules are the locked ones, nothing is dropped, and one crisis repeats."""

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

from bdpl.planning import experiment
from bdpl.planning.runner import DEFAULT_PLAN, bench, identity, load_plan
from bdpl.planning.unseen import read_form, run_unseen

FORM = Path("experiments/planning/unseen/crises.csv")
EVIDENCE = Path("docs/studies/unseen-crises/evidence/results.json")
LOCKED = "675dabfec8f18f89"


@pytest.fixture(scope="module")
def got():
    return json.loads(EVIDENCE.read_text())


def test_rules_and_form_are_the_recorded_ones(got):
    plan = load_plan(DEFAULT_PLAN)
    assert identity(plan, bench(plan)[1])[0] == got["locked_run_id"] == LOCKED
    assert hashlib.sha256(FORM.read_bytes()).hexdigest() == got["form_sha256"]


def test_nothing_is_dropped(got):
    plan, crises = load_plan(DEFAULT_PLAN), read_form(FORM)
    want = {(c, p.policy_id, a) for c in crises for p in plan.policies for a in plan.contributions_bob}
    assert len(crises) == 15 and sum(map(len, crises.values())) == 17
    assert {(r["case"], r["policy"], r["contribution"]) for r in got["locked"]} == want and len(got["locked"]) == len(want)


def test_the_stricter_reading_changes_one_line():
    spec = importlib.util.spec_from_file_location("make_evidence", "experiments/planning/unseen/make_evidence.py")
    made = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(made)
    assert made.not_replaced().__code__.co_filename == "not_replaced"


@pytest.fixture
def own_paths():
    """The simulator keeps its paths for the whole process, whatever the plan. Other tests use smaller plans."""
    experiment._paths.cache_clear()
    yield
    experiment._paths.cache_clear()


def test_one_crisis_repeats(got, tmp_path, own_paths):
    """The locked command alone, without the measures added for the explanation."""
    name = "H08 Sri Lanka FX crisis"
    head, *lines = FORM.read_text().splitlines()
    own = tmp_path / "one.csv"
    own.write_text("\n".join([head, *(x for x in lines if x.startswith(name))]) + "\n")
    b = bench(load_plan(DEFAULT_PLAN))[0]
    b = type(b)(b.plan.model_copy(update={"contributions_bob": (3e9,)}), b.lab, b.tuning)
    recorded = {r["policy"]: r for r in got["locked"] if r["case"] == name and r["contribution"] == 3e9}
    for r in run_unseen(b, own)["rows"]:
        for k in ("unserved_share", "big_rises", "average_price", "end_position_p50"):
            assert r[k] == pytest.approx(recorded[r["policy"]][k], rel=1e-6)
        assert r["broken"]["share"] == recorded[r["policy"]]["broken"]["share"]
