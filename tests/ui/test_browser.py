"""S13 in a real browser: one valid and one invalid walkthrough, warnings, keyboard, phone, and downloads equal to the engine (E71 to E75).

Needs ``uv sync --group ui`` and Chromium. Skipped without them, unless ``BDPL_REQUIRE_BROWSER`` is set (CI).
"""

import csv
import io
import json
import os
import re
import threading

import pytest

from bdpl.ui import evidence, scenario, server

if os.environ.get("BDPL_REQUIRE_BROWSER"):
    import playwright.sync_api as pw
else:
    pw = pytest.importorskip("playwright.sync_api")

VIEWS = ("resumen", "comparar", "crisis", "planificar", "escenario", "estudios", "evidencia")


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch(executable_path=os.environ.get("BDPL_CHROMIUM"))
        except pw.Error:
            if os.environ.get("BDPL_REQUIRE_BROWSER"):
                raise
            pytest.skip("no Chromium here")
        yield b
        b.close()


@pytest.fixture(scope="module")
def desk():
    return scenario.Desk.open()


@pytest.fixture(scope="module")
def url(desk):
    with server.Server(0, desk) as s:
        threading.Thread(target=s.serve_forever, daemon=True).start()
        yield f"http://{server.HOST}:{s.server_address[1]}/"
        s.shutdown()


@pytest.fixture
def tab(browser, url):
    """A desktop page that fails the test on any script error or blocked resource."""
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    wrong = []
    page.on("pageerror", lambda e: wrong.append(str(e)))
    page.on("console", lambda m: wrong.append(m.text) if m.type == "error" and "422" not in m.text else None)
    page.goto(url)
    yield page
    page.close()
    assert wrong == []


def go(page, view):
    page.click(f'nav a[href="#{view}"]')
    page.wait_for_selector(f"#v-{view}")


def saved(page, button):
    with page.expect_download() as d:
        page.click("#" + button)
    return d.value.suggested_filename, d.value.path().read_text(encoding="utf-8-sig")


def test_e71_every_view_and_download_carries_the_same_id(tab):
    panel = evidence.bundle()["id"]
    for view in VIEWS:
        go(tab, view)
        assert panel in tab.inner_text("#panel-id")
        assert tab.locator("nav a[aria-current]").get_attribute("href") == "#" + view
        assert not re.search(r"\b(undefined|NaN|null|false|true|Infinity)\b", tab.inner_text("main"))
    for view, button in (("resumen", "informe-resumen"), ("comparar", "csv-comparar"), ("comparar", "informe-comparar"), ("crisis", "csv-crisis"), ("crisis", "informe-crisis"),
                         ("planificar", "informe-plan"), ("evidencia", "csv-resultados-casos"), ("evidencia", "csv-resultados-crisis"), ("evidencia", "json-panel")):
        go(tab, view)
        assert panel in saved(tab, button)[1], button


def test_e71_e75_a_scenario_from_the_form_to_the_file(tab, desk):
    go(tab, "escenario")
    tab.fill("#e0-diesel", "40")
    tab.check("#regla-e-OWN_CAP_SAFE")
    tab.fill("#tope-propio", "0.8")
    tab.click("#calcular")
    tab.wait_for_selector("#resultado", timeout=60_000)
    name, text = saved(tab, "json-resultado")
    got = json.loads(text)
    asked = scenario.read(saved(tab, "json-escenario")[1])  # the downloaded scenario is a valid input
    assert asked.events[0].diesel == 40 and asked.own_cap == 0.8 and len(asked.rules) == 3
    assert got == json.loads(json.dumps(scenario.run(desk, asked)))
    assert got["run_id"] in name and got["run_id"] in tab.inner_text("#corrida") and got["run_id"] in saved(tab, "informe-escenario")[1]
    lines = list(csv.DictReader(io.StringIO(saved(tab, "csv-escenario")[1])))
    assert len(lines) == 3 * 37 and {x["corrida"] for x in lines} == {got["run_id"]}
    assert float(lines[36]["precio_p50"]) == got["rows"][0]["months"]["price"]["p50"][36]


def test_e72_wrong_values_give_a_message_and_no_result(tab):
    go(tab, "escenario")
    tab.click("#calcular")
    tab.wait_for_selector("#resultado", timeout=60_000)
    for field, value, said in (("aporte", "-1", "entre 0 y 1"), ("e0-fx", "-90", "entre −50 y 400"), ("fondo-propio", "", "Escribe un número")):
        before = tab.input_value("#" + field)
        tab.fill("#" + field, value)
        tab.click("#calcular")
        assert said in tab.inner_text(f"#{field}-err") and tab.get_attribute("#" + field, "aria-invalid") == "true"
        assert tab.locator("#resultado").count() == 0
        assert tab.evaluate("document.activeElement.id") == field
        tab.fill("#" + field, before)
    tab.fill("#e0-diesel", "")
    tab.click("#calcular")
    assert "no cambia nada" in tab.inner_text("#form-escenario")
    go(tab, "planificar")
    tab.fill("#precio-plan", "-5")
    assert "Corrige los datos" in tab.inner_text("main") and tab.locator(".range").count() == 0


def test_e73_failures_gaps_and_warnings_are_visible(tab):
    warning = tab.inner_text("#status")
    assert "no probabilidades" in warning and "recomendaciones" in warning
    assert "No es el precio de hoy" in tab.inner_text("main") and "Ninguna regla está recomendada" in tab.inner_text("main")
    go(tab, "comparar")
    main = tab.inner_text("main")
    assert main.count("No paga ni abastece") == 2 and "Tope de Bs 0,60 al mes, sin válvula" in main
    tab.select_option("#caso", "u:H08 Sri Lanka FX crisis")
    assert "No paga a tiempo" in tab.inner_text("main table >> nth=0")
    for rule in ("PASS", "CAP_100"):
        tab.check("#regla-" + rule)
    tab.locator("#regla-CAP_060").click()
    assert not tab.is_checked("#regla-CAP_060") and "hasta 4 reglas" in tab.inner_text("main")
    go(tab, "crisis")
    assert "No abastece" in tab.inner_text("main")
    go(tab, "evidencia")
    main = tab.inner_text("main")
    assert "Aproximación" in main and "No está en el repositorio" in main and "revisión independiente" in main


def test_e73_no_rule_passes_is_said_plainly(tab):
    """With the smallest fund and a war plus a dollar shortage, every rule breaks a limit."""
    go(tab, "comparar")
    tab.select_option("#caso", "c:BOTH")
    tab.select_option("#fondo", "0.5")
    assert "Ninguna regla cumple los dos límites" in tab.inner_text("main")


def test_e73_keyboard_alone_is_enough(tab):
    tab.keyboard.press("Tab")
    assert tab.evaluate("document.activeElement.className") == "skip"
    tab.keyboard.press("Tab")
    tab.keyboard.press("Tab")
    tab.keyboard.press("Tab")
    tab.keyboard.press("Enter")
    tab.wait_for_selector("#v-crisis")
    assert tab.evaluate("document.activeElement.tagName") == "H1"
    chart = tab.locator("main svg").first
    chart.focus()
    tab.keyboard.press("End")
    assert "Mes 36" in tab.inner_text(".tip >> nth=0")
    unnamed = tab.evaluate("[...document.querySelectorAll('input,select,button,svg[tabindex]')].filter(e => !(e.labels?.length || e.textContent.trim() || e.ariaLabel)).length")
    assert unnamed == 0 and tab.get_attribute("html", "lang") == "es"


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_e73_a_phone_never_scrolls_sideways(browser, url, scheme):
    page = browser.new_page(viewport={"width": 360, "height": 740}, color_scheme=scheme)
    for view in VIEWS:
        page.goto(url + "#" + view)
        page.wait_for_selector("#v-" + view)
        assert page.evaluate("document.documentElement.scrollWidth") <= 360, view
    page.close()


def test_read_only_copy_opens_from_a_file_and_does_not_calculate(browser, tmp_path):
    out = tmp_path / "panel.html"
    out.write_bytes(server.page(live=False)[0])
    page = browser.new_page()
    page.goto(out.as_uri() + "#escenario")
    assert page.is_disabled("#calcular") and "solo lectura" in page.inner_text("#solo-lectura")
    assert scenario.read(saved(page, "bajar-escenario")[1]).events[0].diesel == 66
    page.close()
