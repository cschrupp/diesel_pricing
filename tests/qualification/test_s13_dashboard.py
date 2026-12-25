"""S13 without a browser: the page says what the evidence says, scenarios are the locked simulator, and the server gives nothing else (E71, E72, E74, E75)."""

import csv
import http.client
import json
import shutil
import threading
from pathlib import Path

import pytest

from bdpl.__main__ import main
from bdpl.dollar import kernel
from bdpl.planning import experiment
from bdpl.planning.runner import bench
from bdpl.ui import evidence, scenario, server
from bdpl.ui import texts as t
from bdpl.ui.scenario import ScenarioError, read

PLANNING = Path("docs/studies/planning/evidence/675dabfec8f18f89")
TODAY = Path("docs/studies/todays-rule/evidence/bed5fa7cb6ba09dd")
DOLLAR = Path("docs/studies/dollar-fund/evidence/998262da62e0bbdc")
CHECK = Path("docs/studies/dollar-fund/evidence/dollar_limit_check.json")
UNSEEN = Path("docs/studies/unseen-crises/evidence/results.json")
GULF, SHOCK = "H04 Gulf oil shock", "S13 Maritime and FX shock"


def records(table):
    return [dict(zip(table["columns"], r, strict=True)) for r in table["rows"]]


@pytest.fixture(scope="module")
def shown():
    return evidence.bundle()


@pytest.fixture(scope="module")
def desk():
    return scenario.Desk.open()


@pytest.fixture(scope="module")
def here(desk):
    with server.Server(0, desk) as s:
        threading.Thread(target=s.serve_forever, daemon=True).start()
        yield s
        s.shutdown()


# ---------------------------------------------------------------- E71, E75: the numbers


def test_e75_every_recorded_row_is_shown_and_equal_to_the_run(shown):
    with (PLANNING / "rules.csv").open() as f:
        want = {(r["case"], r["policy"], float(r["contribution"]) / 1e9): r for r in csv.DictReader(f)}
    got = {(r["case"], r["rule"], r["fund_bn"]): r for r in records(shown["planning"])}
    assert got.keys() == want.keys() and len(got) == 19 * 14 * 7
    for k, r in got.items():
        for name in ("broken_share", "broken_high", "unserved_share", "big_rises", "average_price"):
            assert r[name] == pytest.approx(float(want[k][name]), rel=1e-8), (k, name)
        assert (str(r["pays"]), str(r["supplies"])) == (want[k]["pays"], want[k]["supplies"])
    with (PLANNING / "planning.csv").open() as f:
        ranges = {(r["case"], r["policy"], float(r["contribution"]) / 1e9, int(r["months_ahead"])): r for r in csv.DictReader(f) if r["what"] == "average" and r["how"] == "informed"}
    for (case, rule, fund, months), w in ranges.items():
        for q in ("p10", "p90", "over_10"):
            assert got[case, rule, fund][f"plan{months}_{q}"] == pytest.approx(float(w[q]), rel=1e-8, abs=1e-12)


def test_every_crisis_is_shown_with_its_failures(shown):
    want = json.loads(UNSEEN.read_text())
    got = {(r["case"], r["rule"], r["fund_bn"]): r for r in records(shown["unseen"])}
    assert len(got) == 16 * 14 * 7
    for r in want["locked"] + want["no_crisis"]:
        g = got[r["case"], r["policy"], r["contribution"] / 1e9]
        assert (g["pays"], g["supplies"], g["broken_share"]) == (r["pays"], r["supplies"], r["broken"]["share"])
    passed = {p: sum(r["pays"] and r["supplies"] for k, r in got.items() if k[1:] == (p, 3) and k[0] != t.NO_CRISIS) for p in t.PROPOSALS}
    assert passed == {"AVERAGE_6M_SAFE": 11, "CAP_100_SAFE": 12}


def test_the_fund_in_dollars_is_shown_as_the_study_has_it(shown):
    """The owner's design (dollars from the central bank) and the fund in bolivianos, every case and amount."""
    want = {(r["case"], r["policy"], r["holding"], r["contribution"] / 1e9): r for r in json.loads((DOLLAR / "report.json").read_text())["rows"]}
    got = {(r["case"], r["rule"], r["held"], r["fund_bn"]): r for r in records(shown["dollar"])}
    from_bank = {"USD": "USD_BCB", "BOB": "BOB"}
    assert {(c, p, from_bank[h], bn) for c, p, h, bn in got} == {k for k in want if k[2] in from_bank.values()}
    for (case, rule, held, bn), r in got.items():
        w = want[case, rule, from_bank[held], bn]
        assert (r["pays"], r["broken_share"]) == (w["pays"], w["broken"]["share"])
        for name in ("big_rises", "average_price", "end_position_usd_p50", "filled_time"):
            assert r[name] == pytest.approx(w[name], rel=1e-8)
        for months in (3, 6, 12):
            assert (r[f"plan{months}_p90"] is not None) == (case == "ORDINARY")
            if case == "ORDINARY":
                assert r[f"plan{months}_p90"] == pytest.approx(w["planning"][str(months)]["p90"], rel=1e-8)
    crises = set(t.CRISES) - {t.NO_CRISIS}
    paid = lambda rule, held, only=None: sum(r["pays"] for k, r in got.items() if k[1:] == (rule, held, 3) and (only is None or k[0] in only))
    assert [(paid(p, "USD"), paid(p, "BOB"), paid(p, "USD", crises)) for p in t.PROPOSALS] == [(36, 34, 14), (36, 34, 14)]
    assert shown["bank"] == {"start_musd": 776.0, "keeps_musd": 106.0}


def test_the_four_readings_are_those_of_the_check(shown):
    got = {(r["reading"], r["case"], r["rule"], r["held"]): r for r in records(shown["readings"])}
    assert len(got) == 4 * 37 * 2 * 2
    held = {"USD_BCB": "USD", "BOB": "BOB"}
    for w in json.loads(CHECK.read_text())["rows"]:
        if w["holding"] in held and w["policy"] in t.PROPOSALS:
            r = got[w["reading"], w["case"], w["policy"], held[w["holding"]]]
            assert (r["unserved_share"], r["broken_share"]) == pytest.approx((w["unserved_share"], w["broken_share"]), rel=1e-8)
            assert r["pays"] == (w["broken_high"] < 0.01)
    paid = {x: [sum(r["pays"] for k, r in got.items() if k[0] == x and k[2:] == (p, h)) for p in t.PROPOSALS for h in ("BOB", "USD")] for x in ("RECORDED", *t.LINKS)}
    assert paid == {"RECORDED": [34, 36, 34, 36], "FITTED": [34, 36, 34, 36], "STEADY": [36, 35, 36, 35], "FREE": [28, 36, 32, 36]}


def test_the_story_never_passes_a_figure_of_the_other_fund_as_its_own():
    """Today's rule was compared only with the fund in bolivianos, and the page says so wherever it uses that comparison."""
    story = Path("src/bdpl/ui/page/relato.js").read_text()
    for said in ("Esta comparación se hizo con el fondo guardado en bolivianos", "Solo se comparó con el fondo en bolivianos", "En la prueba con el fondo en bolivianos se paga", "según una prueba hecha con el mismo fondo en bolivianos"):
        assert said in story
    assert "Falta repetirla con el fondo en dólares" in " ".join(t.CAVEATS)
    for withdrawn in ("44%", "29%", "53%"):
        assert withdrawn not in story


def test_todays_rule_is_shown_as_the_study_has_it(shown):
    with (TODAY / "rules.csv").open() as f:
        want = {(r["case"].removeprefix("CRISES/"), r["link"], r["rule"]): r for r in csv.DictReader(f)}
    got = records(shown["today"])
    assert len(got) == 22 * 3 * 3
    back = {v: k for k, v in t.TODAY.items()}
    for r in got:
        w = want[r["case"], r["link"], back[r["rule"]]]
        for name in ("unserved_share", "big_rises", "average_price", "broken_share"):
            assert r[name] == pytest.approx(float(w[name]), rel=1e-8)
        for months in (3, 6, 12):
            for q in ("p10", "p90"):
                assert r[f"plan{months}_{q}"] == pytest.approx(float(w[f"budget_{months}m_informed_{q}"]), rel=1e-8)
                assert r[f"flat{months}_{q}"] == pytest.approx(float(w[f"budget_{months}m_today_{q}"]), rel=1e-8)
    assert {r["case"] for r in got} == set(t.MAIN_CASES) | (set(t.CRISES) - {t.NO_CRISIS})
    useful = lambda rule, main: sum(bool(r["useful"]) for r in got if (r["link"], r["rule"]) == ("FITTED", rule) and (r["case"] in t.MAIN_CASES) == main)
    assert [useful(k, m) for k in t.PROPOSALS for m in (True, False)] == [2, 0, 7, 10]


def test_e75_paths_of_another_study_are_never_borrowed(desk):
    plan = desk.bench.old.plan
    other, _ = bench(plan.model_copy(update={"paths": 60}))
    experiment._start(other)
    experiment._paths.cache_clear()
    assert len(experiment._paths(plan.cases[0].condition, "ORDINARY", False)[0]) == 60
    assert scenario.run(desk, read(json.dumps({"rules": ["CAP_100_SAFE"]})))["paths"] == plan.paths == 5000


def test_e75_a_recorded_crisis_asked_for_again_gives_the_recorded_numbers(desk):
    recorded, form = json.loads((DOLLAR / "report.json").read_text()), json.loads(UNSEEN.read_text())
    whole = ("start", "lasts")
    events = [{k: int(v) if k in whole else v for k, v in e.items() if k != "type"} for e in form["crises"][SHOCK]]
    got = scenario.run(desk, read(json.dumps({"events": events})))
    assert got["locked_run_id"] == recorded["run_id"] and [r["rule"] for r in got["rows"]] == list(t.PROPOSALS)
    names = {"peak_price": "peak_price_p50", "first_missed_month": "first_break_month_p50", "missed_days": "broken_days_p50", "owed_most": "owed_most_p50"}
    same = ("unserved_share", "big_rises", "largest_rise_p50", "average_price", "end_position_usd_p50", "end_fund_usd_p50", "filled_time", "owing_at_the_end")
    for r in got["rows"]:
        want = next(x for x in recorded["rows"] if (x["case"], x["policy"], x["holding"], x["contribution"]) == (SHOCK, r["rule"], "USD_BCB", 3e9))
        assert r["broken"]["share"] == want["broken"]["share"] and r["pays"] == want["pays"]
        for mine, theirs in {**{k: k for k in same}, **names}.items():
            assert r[mine] == pytest.approx(want[theirs], rel=1e-8), mine
        for mine, theirs, unit in (("price", "price", 1), ("cost", "cost", 1), ("fund_musd", "fund_usd", 1e6), ("waiting_mbob", "waiting", 1e6)):
            assert r["months"][mine]["p50"] == pytest.approx([x / unit for x in want["months"][theirs]], rel=1e-6, abs=1e-3), mine


def test_own_cap_and_charge_change_only_what_they_name(desk):
    own = scenario._policy(desk.bench, scenario.OWN_CAP, read('{"rules":["OWN_CAP_SAFE"],"own_cap":1}'))
    same = desk.bench.old.plan.policy("CAP_100_SAFE")
    assert own.controller == same.controller and own.valve == same.valve
    none = scenario._policy(desk.bench, "CAP_100_SAFE", read('{"levy_max":0.05}')).controller.reserve
    assert (none.levy_min, none.levy_max) == (none.levy_max, none.levy_max) and float(none.levy_max) == 0.05


def test_e71_the_run_id_names_the_scenario(desk):
    a, b = read('{"fund_bn":3}'), read('{"fund_bn":3.0,"events":[]}')
    assert desk.run_id(a) == desk.run_id(b) != desk.run_id(read('{"fund_bn":3.1}'))


# ---------------------------------------------------------------- E72: invalid input


@pytest.mark.parametrize(("data", "field"), [
    ('{"levy_max":-0.1}', "levy_max"), ('{"fund_bn":0}', "fund_bn"), ('{"fund_bn":60}', "fund_bn"), ('{"fund_bn":true}', "fund_bn"), ('{"fund_bn":"3"}', "fund_bn"),
    ('{"events":[{"start":1,"lasts":2,"fx":-90}]}', "events.0.fx"), ('{"events":[{"start":1.5,"lasts":2,"fx":9}]}', "events.0.start"), ('{"events":[{"start":1,"fx":9}]}', "events.0.lasts"),
    ('{"events":[{"start":1,"lasts":2}]}', "events.0"), ('{"rules":["../../etc/passwd"]}', "rules.0"), ('{"rules":[]}', "rules"), ('{"rules":["PASS","PASS"]}', ""), ('{"own_cap":1}', ""),
    ('{"formula":"__import__(1)"}', "formula"), ('{"fund_bn":NaN}', ""), ('{"fund_bn":1e999}', "fund_bn"), ('{"rules":["CORRIDOR_SAFE"]}', "rules.0"), ('{"schema_version":1}', "schema_version"), ("[]", ""), ("", ""), ("[" * 5000, ""),
    (json.dumps({"events": [{"start": 1, "lasts": 1, "fx": 1}] * 4}), "events"), (json.dumps({"rules": ["PASS", "CAP_060", "CAP_100", "PASS_SAFE", "CORRIDOR_SAFE"]}), "rules"),
])
def test_e72_wrong_scenarios_are_refused_by_field(data, field):
    with pytest.raises(ScenarioError) as exc:
        read(data)
    assert field in [p["field"] for p in exc.value.problems] and all(p["message"] for p in exc.value.problems)


def test_e72_missing_or_altered_evidence_stops_the_page(tmp_path, monkeypatch, capsys):
    folder = tmp_path / "675dabfec8f18f89"
    shutil.copytree(PLANNING, folder)
    evidence.verified(folder)
    text = (folder / "report.json").read_text()
    (folder / "report.json").write_text(text.replace('"pays": false', '"pays": true', 1))
    with pytest.raises(evidence.EvidenceError, match="no coincide"):
        evidence.verified(folder)
    monkeypatch.chdir(tmp_path)
    evidence.bundle.cache_clear()
    try:
        assert main(["ui", "build", "--out", str(tmp_path / "panel.html")]) == 2
    finally:
        evidence.bundle.cache_clear()
    assert "falta la evidencia" in capsys.readouterr().err and not (tmp_path / "panel.html").exists()


# ---------------------------------------------------------------- E74: what the server and the page give away


def ask(s, method="GET", path="/", body=None, **headers):
    c = http.client.HTTPConnection(server.HOST, s.server_address[1], timeout=60)
    c.request(method, path, body, {"Content-Type": "application/json"} | {k.replace("_", "-"): v for k, v in headers.items()})
    r = c.getresponse()
    got = r.status, r.read(), dict(r.getheaders())
    c.close()
    return got


def test_e74_only_the_page_and_the_scenario_exist(here):
    assert here.server_address[0] == "127.0.0.1"
    status, html, headers = ask(here)
    assert status == 200 and b"<title>" in html
    assert "script-src 'sha256-" in headers["Content-Security-Policy"] and "unsafe" not in headers["Content-Security-Policy"]
    for path in ("/../pyproject.toml", "/etc/passwd", "/page/app.js", "/%2e%2e/README.md", "/?x=1"):
        assert ask(here, path=path)[0] == 404
    assert ask(here, "POST", "/", "{}")[0] == 404
    assert ask(here, "DELETE")[0] == 501


def test_e74_other_sites_and_oversized_or_wrong_requests_are_refused(here):
    assert ask(here, Host="evil.example")[0] == 403
    assert ask(here, "POST", server.API, "{}", Origin="https://evil.example")[0] == 403
    assert ask(here, "POST", server.API, "{}", Content_Type="text/plain")[0] == 415
    assert ask(here, "POST", server.API, " " * (server.MAX_BODY + 1))[0] == 413
    assert ask(here, "POST", server.API, "{}", Content_Length="-1")[0] == 413
    status, body, _ = ask(here, "POST", server.API, '{"levy_max":-1}')
    assert status == 422 and json.loads(body)["problems"][0]["field"] == "levy_max"


def test_e74_one_scenario_at_a_time(here):
    with here.busy:
        assert ask(here, "POST", server.API, "{}")[0] == 429
    assert here.busy.acquire(blocking=False)
    here.busy.release()


def test_e74_nothing_private_is_in_the_page(shown):
    html = server.page(live=False)[0].decode()
    crises = Path("experiments/planning/unseen/crises.csv").read_text().splitlines()[1:]
    for note in (line.rsplit(",", 1)[-1].strip('"') for line in crises):
        assert note not in html
    for word in ("dossier", "@gmail", "/home/", "/mnt/"):
        assert word not in html
    assert "eval(" not in html and "innerHTML" not in html and "new Function" not in html
    assert {"id", "sources", "caveats", "gaps"} <= shown.keys()


def test_locked_code_is_untouched(desk):
    assert desk.locked_run_id == "998262da62e0bbdc" and kernel.simulate.__module__ == "bdpl.dollar.kernel"


def test_cli_writes_once_and_repeats_a_scenario(tmp_path, capsys, desk):
    out = tmp_path / "x" / "panel.html"
    assert main(["ui", "build", "--out", str(out)]) == 0 and main(["ui", "build", "--out", str(out)]) == 3
    capsys.readouterr()
    bad = tmp_path / "s.json"
    bad.write_text('{"levy_max":2}')
    assert main(["ui", "scenario", str(bad)]) == 2 and main(["ui", "scenario", str(tmp_path / "none.json")]) == 2
    capsys.readouterr()
    bad.write_text('{"rules":["PASS"]}')
    assert main(["ui", "scenario", str(bad)]) == 0
    assert json.loads(capsys.readouterr().out)["run_id"] == desk.run_id(read(bad.read_bytes()))
