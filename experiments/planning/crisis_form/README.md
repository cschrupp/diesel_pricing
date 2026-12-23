# Crisis form

- `crises.csv`: the empty form as `python -m bdpl.planning unseen` reads it.
- `make_form.py`: writes the same form as a spreadsheet with instructions, the 14 types and what was already used. It needs openpyxl, which is not a project dependency.

The filled form stays with its author until the rules are locked. Do not commit a filled form before that. To convert the spreadsheet, save the sheet "Your crises" as CSV without its help line (row 2).
