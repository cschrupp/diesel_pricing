"""Writes the crisis form for a person to fill in: ``python make_form.py OUT.xlsx``. Needs openpyxl, which the project itself does not use.

The sheet "Your crises" has the columns of ``crises.csv``; saved as CSV it is what ``python -m bdpl.planning unseen`` reads.
"""

import csv
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

COLUMNS = next(csv.reader(Path(__file__).with_name("crises.csv").open(encoding="utf-8")))
ROWS = 40
HELP = {
    "Crisis name": "Your own name. Two events in one crisis: use the same name on two rows",
    "Type": "Pick from the list (see sheet 'Crisis types')",
    "Starts in month": "1 to 30, counted from the launch of the fund",
    "Lasts (months)": "1 to 36",
    "Diesel price %": "Change in the world price. +40 = 40% dearer, -20 = 20% cheaper",
    "Crude oil price %": "Only if you have no diesel figure. Never fill both for the same event",
    "Freight and supplier premium %": "Change in shipping cost and supplier margin",
    "Dollar rate %": "Change in bolivianos per dollar. +25 = the dollar costs 25% more",
    "Dollars leaving (USD million a month)": "Extra dollars leaving the reserves each month",
    "Fuel need %": "Change in the diesel Bolivia needs. -10 = 10% less",
    "Neighbours' pump price %": "Change across the border, besides what world prices do",
    "Cargoes lost %": "Share of the cargoes that never load. 100 = none arrive",
    "Cargo delay (days)": "Extra days each cargo takes",
    "World prices afterwards": "When it ends: back to normal, half stays or all stays",
    "Dollar rate afterwards": "The same, for the dollar",
    "Source or note": "Where the figures come from: link, book or your own estimate",
}
# (type, what happens, columns to fill, sizes the rules have already met)
TYPES = [
    ("1 Crude supply shock", "War or conflict where oil is produced", "Diesel or crude price", "Crude +10, +30, +60%; 1 to 12 months"),
    ("2 Sea passage blocked", "A strait or canal that tankers use is closed", "Diesel or crude price, freight, cargoes lost, delay", "Crude +10 to +50%, freight +10 to +50%, 7 to 30 days late; 2 weeks to 3 months"),
    ("3 Longer shipping route", "Ships must go around; dearer and slower", "Freight, delay", "Freight +25 to +100% on one route, 7 to 30 days late; 1 to 6 months"),
    ("4 Sanctions on suppliers", "Some suppliers can no longer sell to us", "Cargoes lost, freight and premium", "10, 30, 60% of cargoes lost; 1 to 6 months"),
    ("5 Refinery loss", "Refineries stop: diesel rises more than crude", "Diesel price", "About +10, +25, +50%; 1 to 6 months"),
    ("6 Producers cut output", "Oil producers agree to sell less", "Diesel or crude price", "Crude +10, +20, +40%; 6 months or more"),
    ("7 Exporting country bans sales", "A neighbour or supplier keeps its fuel", "Cargoes lost", "20, 50, 100% of one supplier; 2 weeks to 6 months"),
    ("8 Road, river or port closed", "Blockade, flood or a supplier that fails", "Cargoes lost, delay", "25, 50, 100% of the main route; 1 week to 3 months"),
    ("9 World recession", "Diesel gets cheaper and less is used", "Diesel price, fuel need", "Diesel -20, -40, -60%; need -3 to -12%; 1 to 12 months"),
    ("10 Dollar shortage", "Dollars run out or the boliviano falls", "Dollar rate, dollars leaving", "Dollar +10, +20, +50%; USD 75, 150, 300 million a month; up to 12 months"),
    ("11 Several at once", "For example a war and a dollar shortage", "One row for each event, same crisis name", "Diesel +15 to +60% with dollar +10 to +50%; 3 to 12 months"),
    ("12 Second crisis after the first", "It hits before the fund has recovered", "One row for each event, same crisis name", "Diesel +30% twice, 1 to 6 months apart"),
    ("13 Recession in Bolivia", "The country needs less diesel", "Fuel need; dollars leaving if exports fall too", "Need -5, -10% for a year; -20% for two years"),
    ("14 Diesel leaves over the borders", "Neighbours become much dearer", "Neighbours' pump price", "Neighbours follow world prices, or keep theirs fixed. No jump of their own tested yet"),
]
USED = [
    ("Any world diesel price move from mid-2006 to August 2026", "Partly seen", "These months are the raw material for the simulated prices. A named crisis inside them is not new to the rules, only its size and mix may be."),
    ("2007 to 2010, oil peak and financial crisis", "Seen", "Replayed month by month."),
    ("2014 to 2017, oil price war", "Seen", "Replayed month by month."),
    ("December 2019 to June 2021, pandemic", "Seen", "Replayed month by month."),
    ("December 2021 to December 2023, war in Ukraine", "Seen", "Replayed month by month."),
    ("December 2025 to August 2026", "Seen", "Replayed month by month."),
    ("Attacks on Russian refineries", "Partly seen", "No case was built on them, but world prices up to August 2026 are in our data. What happened after August 2026 is not."),
    ("Bolivia's dollar shortage since 2023", "Seen", "It was used to set when dollars start to be rationed."),
    ("Bolivia's parallel dollar rate, August 2024 to December 2026", "Seen", "It is one of the exchange rate models."),
    ("Any crisis before mid-2006", "Not seen", "Best choice for this test."),
    ("Road blockades in Bolivia, any year", "Not seen", "Only invented closures were tested. No real blockade was used."),
    ("Crises of other importing countries", "Not seen", "Nothing from other countries was used, except world prices."),
]

INK, HEAD, FILL, SOFT = "1F2933", "1F4E78", "FFF2CC", "F3F6F9"
line = Border(*(Side(style="thin", color="C9D1D9"),) * 4)


def put(ws, row, col, text, *, bold=False, size=10, color=INK, fill=None, box=False, center=False):
    c = ws.cell(row, col, text)
    c.font, c.alignment = Font(name="Arial", size=size, bold=bold, color=color), Alignment(wrap_text=True, vertical="center" if center else "top", horizontal="center" if center else None)
    if fill:
        c.fill = PatternFill("solid", fgColor=fill)
    if box:
        c.border = line
    return c


def table(ws, row, head, rows, heights):
    for j, h in enumerate(head, 1):
        put(ws, row, j, h, bold=True, color="FFFFFF", fill=HEAD, box=True)
    for i, r in enumerate(rows, row + 1):
        for j, x in enumerate(r, 1):
            put(ws, i, j, x, box=True, bold=j == 1)
        ws.row_dimensions[i].height = heights


def widths(ws, *w):
    for j, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(j)].width = x


wb = Workbook()
ws = wb.active
ws.title = "Start here"
ws.sheet_view.showGridLines = False
widths(ws, 4, 100)
put(ws, 1, 2, "Crises for the final test of the fund", bold=True, size=16, color=HEAD)
put(ws, 2, 2, "You choose the crises, so that the pricing rules meet something their author has never seen.")
steps = ["Choose past crises. Sheet 'Already used' shows which ones the rules have met. The best ones are marked 'Not seen'.",
         "In 'Your crises', fill one row for each event. Only the yellow cells. Leave a cell empty when nothing changes.",
         "Use real figures where you can, and write the source. A rough figure is fine. The sheet 'Crisis types' says which columns matter for each type.",
         "Try to cover several types, some milder and some worse than the sizes already tested. Eight to fifteen crises are enough.",
         "Keep the file to yourself. Do not mention the crises or their figures in the project until Claude confirms that the rules are locked.",
         "After that, upload the file in the project thread. Every crisis in it is run and reported, also those where the fund fails. The rules are not changed to pass them."]
for i, s in enumerate(steps, 1):
    put(ws, 3 + i, 1, i, bold=True, color=HEAD)
    put(ws, 3 + i, 2, s)
    ws.row_dimensions[3 + i].height = 30
put(ws, 11, 2, "Example of a filled row (this one was already tested, so do not use it)", bold=True, color=HEAD)
ex = {"Crisis name": "War example", "Type": "1 Crude supply shock", "Starts in month": "3", "Lasts (months)": "6", "Diesel price %": "30", "Freight and supplier premium %": "38",
      "World prices afterwards": "Back to normal", "Source or note": "Invented"}
for i, (k, v) in enumerate(ex.items(), 12):
    put(ws, i, 2, f"{k}: {v}", fill=SOFT)

ws = wb.create_sheet("Your crises")
for j, h in enumerate(COLUMNS, 1):
    put(ws, 1, j, h, bold=True, color="FFFFFF", fill=HEAD, box=True, center=True)
    put(ws, 2, j, HELP[h], size=9, color="52606D", fill=SOFT, box=True)
    for i in range(3, ROWS + 3):
        put(ws, i, j, None, fill=FILL, box=True)
widths(ws, 24, 30, 12, 12, 16, 16, 18, 16, 18, 14, 18, 14, 14, 18, 18, 40)
ws.row_dimensions[1].height, ws.row_dimensions[2].height = 48, 78
ws.freeze_panes = "C3"


def rule(column, dv, title, text):
    dv.errorTitle, dv.error, dv.showErrorMessage, dv.allow_blank = title, text, True, True
    c = get_column_letter(COLUMNS.index(column) + 1)
    ws.add_data_validation(dv)
    dv.add(f"{c}3:{c}{ROWS + 2}")


rule("Type", DataValidation(type="list", formula1=f"='Crisis types'!$A$4:$A${3 + len(TYPES)}"), "Type", "Pick a type from the list.")
for c in ("World prices afterwards", "Dollar rate afterwards"):
    rule(c, DataValidation(type="list", formula1='"Back to normal,Half stays,All stays"'), c, "Pick one of the three.")
for c, lo, hi in (("Starts in month", 1, 30), ("Lasts (months)", 1, 36), ("Diesel price %", -90, 400), ("Crude oil price %", -90, 400), ("Freight and supplier premium %", -90, 500), ("Dollar rate %", -50, 400),
                  ("Dollars leaving (USD million a month)", 0, 2000), ("Fuel need %", -80, 100), ("Neighbours' pump price %", -90, 400), ("Cargoes lost %", 0, 100), ("Cargo delay (days)", 0, 120)):
    rule(c, DataValidation(type="decimal", operator="between", formula1=str(lo), formula2=str(hi)), c, f"A number from {lo} to {hi}, without the % sign.")

ws = wb.create_sheet("Crisis types")
ws.sheet_view.showGridLines = False
put(ws, 1, 1, "Every type of crisis we measure", bold=True, size=14, color=HEAD)
table(ws, 3, ["Type", "What happens", "Columns to fill", "Sizes the rules have already met"], TYPES, 30)
widths(ws, 32, 40, 40, 56)
ws.freeze_panes = "A4"

ws = wb.create_sheet("Already used")
ws.sheet_view.showGridLines = False
put(ws, 1, 1, "What the rules have already met", bold=True, size=14, color=HEAD)
table(ws, 3, ["Crisis or period", "Seen by the rules?", "Why"], USED, 30)
widths(ws, 48, 18, 80)
ws.freeze_panes = "A4"
for ws in wb:
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight, ws.sheet_properties.pageSetUpPr.fitToPage = "landscape", 1, 0, True
wb.save(sys.argv[1])
