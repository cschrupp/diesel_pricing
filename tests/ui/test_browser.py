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

TOOLS = ("planificar", "crisis", "escenario", "comparar", "estudios")
VIEWS = ("historia", "formulas", "metodo", "explorar", "evidencia", *TOOLS)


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
    """By the menu, as a visitor would: the tools are one level down."""
    if view in TOOLS:
        page.click('header a[href="#explorar"]')
        page.wait_for_selector("#v-explorar")
        page.click(f'main a[href="#{view}"]')
    else:
        page.click(f'header a[href="#{view}"]')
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
        assert tab.locator("header a[aria-current]").get_attribute("href") == "#" + ("explorar" if view in TOOLS else view)
        assert view not in TOOLS or tab.locator("nav.sub a[aria-current]").get_attribute("href") == "#" + view
        assert not re.search(r"\b(undefined|NaN|null|false|true|Infinity)\b", tab.inner_text("main"))
    for view, button in (("historia", "informe-resumen"), ("comparar", "csv-comparar"), ("comparar", "informe-comparar"), ("crisis", "csv-crisis"), ("crisis", "informe-crisis"),
                         ("planificar", "informe-plan"), ("evidencia", "csv-resultados-dolares"), ("evidencia", "csv-resultados-regla-de-hoy"), ("evidencia", "csv-resultados-supuestos"), ("evidencia", "csv-resultados-casos"), ("evidencia", "csv-resultados-crisis"), ("evidencia", "json-panel")):
        go(tab, view)
        assert panel in saved(tab, button)[1], button


def test_e71_e75_a_scenario_from_the_form_to_the_file(tab, desk):
    go(tab, "escenario")
    tab.fill("#e0-diesel", "40")
    tab.click("text=Cambiar las reglas y el aporte al fondo")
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
        if field == "aporte":
            tab.click("text=Cambiar las reglas y el aporte al fondo")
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
    tab.select_option("#caso", "u:H08 Sri Lanka FX crisis")
    first = tab.inner_text("main table >> nth=0")
    assert first.count("Paga a tiempo") == 2 and first.count("Se atrasa") == 2  # in dollars it pays; in bolivianos it does not
    tab.select_option("#caso", "c:ORDINARY")
    tab.select_option("#moneda", "BOB")
    main = tab.inner_text("main")
    assert "con el fondo guardado en bolivianos" in main
    assert main.count("Falla las dos") == 2 and "Tope de Bs 0,60 al mes, sin válvula" in main
    tab.select_option("#caso", "u:H08 Sri Lanka FX crisis")
    assert "El fondo se atrasa" in tab.inner_text("main table >> nth=0")
    tab.click("text=Comparar con otras reglas")
    for rule in ("PASS", "CAP_100"):
        tab.check("#regla-" + rule)
    tab.locator("#regla-CAP_060").click()
    assert not tab.is_checked("#regla-CAP_060") and "hasta 4 reglas" in tab.inner_text("main")
    go(tab, "crisis")
    assert "✕ Se atrasa" in tab.inner_text("main")
    go(tab, "evidencia")
    main = tab.inner_text("main")
    assert "Aproximación" in main and "No está en el repositorio" in main and "revisión independiente" in main


def plain(text):
    return text.replace("\u00a0", " ")


def number(text):
    return float(re.search(r"[−-]?[\d.]+(?:,\d+)?", text).group().replace("−", "-").replace(".", "").replace(",", "."))


def test_the_story_explains_before_it_shows_tables(tab):
    """A first visit meets the problem, the idea, a crisis and the limits in words, and no run ID or unexplained verdict."""
    heads = tab.locator("main h2").all_inner_texts()
    assert len(heads) == 8 and heads[0].startswith("El problema") and "no puede hacer" in heads[5]
    before = plain(tab.inner_text("main")).split("Las dos reglas, lado a lado")[0]
    assert not re.search(r"[0-9a-f]{16}|percentil|P50|ORDINARY|IC 95", before)
    for rule in ("TODAY", "AVERAGE_6M_SAFE", "CAP_100_SAFE"):
        assert f"{beside('ORDINARY', 'FITTED', rule)['big_rises']:.1f}".replace(".", ",") in tab.inner_text(".hero")


def beside(case, link, rule):
    table = evidence.bundle()["today"]
    return next(r for r in (dict(zip(table["columns"], x, strict=True)) for x in table["rows"]) if (r["case"], r["link"], r["rule"]) == (case, link, rule))


def test_the_story_is_the_fund_in_dollars_from_the_central_bank(tab):
    main = plain(tab.inner_text("main"))
    assert "USD 255 millones una sola vez" in main and "776 millones en divisas y se quedaría con 521" in main and "No regala dinero" in main
    assert all(x in tab.inner_text("#por-que-dolares") for x in ("1,30%", "0,10%", "0,88%", "0,04%"))
    assert "tres de los cuatro supuestos" in main and "Falta repetirla" not in main


def test_missing_diesel_is_a_range_with_its_reason(tab):
    """The share depends on the dollars assumed, so the page never gives one number alone."""
    shown = tab.inner_text("#cuanto-falta")
    assert all(x in shown for x in ("0,5%", "5%", "28%"))
    main = plain(tab.inner_text("main"))
    assert "Ninguna de estas cifras es un pronóstico" in main and "Sin suavizar" not in main and "aun sin crisis" not in main
    go(tab, "crisis")
    got = [beside("H01 1973 oil embargo", link, rule)["unserved_share"] for link in ("FREE", "FITTED", "STEADY") for rule in ("AVERAGE_6M_SAFE", "CAP_100_SAFE")]
    assert f"de {min(got):.0%} a {max(got):.0%} del diésel" in plain(tab.inner_text("#en-palabras"))


def test_the_price_in_force_is_dated_and_used_for_budgets(tab):
    now = evidence.bundle()["price_now"]
    assert now["bob"] == evidence.bundle()["history"][-1]["bob"]
    go(tab, "planificar")
    assert float(tab.input_value("#precio-plan")) == now["bob"] and "24/12/2026" in tab.inner_text("main")


def test_budgets_in_a_crisis_are_the_studys(tab):
    go(tab, "planificar")
    tab.select_option("#situacion-plan", "H08 Sri Lanka FX crisis")
    shown = plain(tab.inner_text("main table >> nth=1"))
    for rule in ("TODAY", "AVERAGE_6M_SAFE", "CAP_100_SAFE"):
        r = beside("H08 Sri Lanka FX crisis", "FITTED", rule)
        assert f"{r['plan6_p90']:+.0%}" in shown


def test_the_litre_calculator_is_the_price_formula(tab):
    lines = {x["id"]: x["bob"] for x in evidence.bundle()["cost"]["lines"]}
    assert "18,86" in tab.inner_text("#precio-litro")
    for name, value in (("diesel", 30), ("dollar", 20)):
        tab.locator("#mover-" + name).fill(str(value))
    abroad = lines["BENCHMARK"] * 1.3 + lines["PREMIUM"] + lines["FREIGHT"] + lines["IMPORT_COSTS"]
    assert number(tab.inner_text("#precio-litro strong")) == pytest.approx((abroad * 1.2 + lines["MARGIN"]) / 0.87, abs=0.0051)


@pytest.mark.parametrize(("rise", "lasts"), [(4, 6), (11, 12), (0, 1)])
def test_the_worked_account_follows_the_rules(tab, rise, lasts):
    """The monthly account on the page against the same rules written again here."""
    go(tab, "formulas")
    tab.fill("#alza", str(rise))
    tab.fill("#dura", str(lasts))
    tab.click("text=Ver la cuenta mes a mes")
    month, fx = 6.0 * 30 * 0.87, 11.75  # BOB million for each boliviano of gap; the page shows the fund in USD million
    for k in range(2):
        shown = [[number(c) for c in r.locator("td").all_inner_texts()] for r in tab.locator("details:has(> summary:text('Ver la cuenta mes a mes')) table").nth(k).locator("tbody tr").all()]
        assert len(shown) == 12
        known, price, fund = [18.86] * 6, 18.86, 3000.0
        for i, (cost, got, _, left) in enumerate(shown):
            now = 18.86 + rise * (i < lasts)
            price = sum(known[-6:]) / 6 if k == 0 else max(price - 1, min(price + 1, known[-1]))
            if fund + month * (price - now) < 1250:
                price = max(price, min(now + 1, now + (1250 - fund) / month))
            fund += month * (price - now)
            known.append(now)
            assert (cost, got) == (pytest.approx(now, abs=0.006), pytest.approx(price, abs=0.006)) and left == pytest.approx(fund / fx, abs=0.06)


def test_e73_no_rule_passes_is_said_plainly(tab):
    """With the smallest fund and a war plus a dollar shortage, every rule breaks a limit."""
    go(tab, "comparar")
    tab.select_option("#moneda", "BOB")
    tab.select_option("#caso", "c:BOTH")
    tab.select_option("#fondo", "0.5")
    assert "Ninguna regla pasa las dos pruebas" in tab.inner_text("main")


def test_e73_keyboard_alone_is_enough(tab):
    tab.keyboard.press("Tab")
    assert tab.evaluate("document.activeElement.className") == "skip"
    for _ in range(4):
        tab.keyboard.press("Tab")
    tab.keyboard.press("Enter")
    tab.wait_for_selector("#v-explorar")
    for _ in range(3):  # past the link to the story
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
