"""Writes ``data/dollars_2022_2026.json``. Needs the BCB reserves spreadsheet, which is not in this repository.

    uv run --with openpyxl python experiments/today/make_link_data.py RESERVES.xlsx
"""

import csv
import datetime
import json
import sys
from pathlib import Path

import openpyxl

HERE = Path(__file__).parent
MARGIN = 0.24  # USD/L above the Gulf price: 2025 imports cost 0.83 USD/L by customs data, against a Gulf mean of 0.588
KG_PER_L = 0.85  # density of diesel; turns customs kilograms into litres

levels = {}
for row in openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True)["Reservas Internacionales mens"].iter_rows(values_only=True):
    when = next((x for x in row if isinstance(x, datetime.datetime)), None)
    if when:
        levels[when.year, when.month] = round([x for x in row if isinstance(x, (int, float))][2])  # total, gold, foreign currency
gulf: dict[tuple[int, int], list[float]] = {}
for r in csv.DictReader((HERE / "data/gulf_ulsd_daily.csv").open()):
    y, m, _ = map(int, r["date"].split("-"))
    gulf.setdefault((y, m), []).append(float(r["usd_per_gallon"]) / 3.785411784)

# USD million spent on imported diesel (INE customs data as reported by IBCE)
SPENT = [("2022", 2022, 1, 12, 2090, False), ("2023", 2023, 1, 12, 1821, True), ("2024", 2024, 1, 12, 1732, True), ("2025", 2025, 1, 12, 1846.8, False)]
periods = []
for name, y, a, b, usd, fit in SPENT:
    months = [(y, m) for m in range(a, b + 1)]
    days = (datetime.date(y + b // 12, b % 12 + 1, 1) - datetime.date(y, a, 1)).days
    price = sum(sum(gulf[k]) / len(gulf[k]) for k in months) / len(months)
    periods.append({"period": name, "used_to_fit": fit, "days": days, "spent_usd_day": round(usd * 1e6 / days), "landed_usd_per_l": round(price + MARGIN, 4),
                    "reserves_musd": [levels[k] for k in months]})
out = {
    "note": "Reserves: foreign currency held by the BCB at the end of each month, USD million, rounded; 2024 on preliminary. Customs records what arrived, not what was paid that month: "
            "suppliers were owed USD 394 million at the end of 2025.",
    "sources": {
        "reserves": "BCB, Reservas internacionales por componentes, monthly to November 2026",
        "spent_2022_2024": "https://www.noticiasfides.com/economia/desde-el-2015-el-estado-destino-mas-de-us-15-000-millones-para-la-importacion-de-gasolina-y-diesel",
        "spent_2025": "https://ibce.org.bo/documentos/informacion-mercado/2025/Principales_productos_importados_2025.pdf (1,891 million kg, USD 1,846.8 million)",
        "gulf": "EIA through FRED, DDFUELUSGULF",
    },
    "margin_usd_per_l": MARGIN, "kg_per_l": KG_PER_L, "periods": periods,
}
(HERE / "data/dollars_2022_2026.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
