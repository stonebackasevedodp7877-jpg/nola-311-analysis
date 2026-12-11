"""Step 1 of the Excel workbook: data sheet, formula summary tables and charts (openpyxl).

Step 2 (python/add_pivots_libreoffice.py) opens this file in LibreOffice, adds real
pivot tables, recalculates every formula and saves the final workbook.

Input : data/clean/nola311_clean.csv, results/cleaning_log.md
Output: excel/_stage1.xlsx
"""
import csv
import os

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN = os.path.join(ROOT, "data", "clean", "nola311_clean.csv")
LOG = os.path.join(ROOT, "results", "cleaning_log.md")
OUT = os.path.join(ROOT, "excel", "_stage1.xlsx")

COLS = ["service_request", "request_type", "request_reason", "responsible_agency",
        "created_date", "created_year", "created_month", "created_weekday", "created_hour",
        "request_status", "outcome", "days_to_close", "close_quality", "council_district"]
NUMERIC = {"created_year", "created_hour", "days_to_close"}
TOP_TYPES = ["Trash/Recycling", "Abandoned Vehicles", "Roads and Streets", "Property Maintenance",
             "Streetlights", "Drainage", "Tree Service", "Street and Traffic Signs",
             "Safety & Permits", "Traffic Signals"]
HEAD = Font(bold=True, color="FFFFFF")
FILL = PatternFill("solid", fgColor="1F4E79")


def header(ws, row, values):
    for i, v in enumerate(values, 1):
        c = ws.cell(row=row, column=i, value=v)
        c.font, c.fill = HEAD, FILL
        c.alignment = Alignment(wrap_text=True, vertical="center")


def text(cell, value):
    """Store as plain text, so nothing from the data can become a formula."""
    cell.value = value
    cell.data_type = "s"


def main() -> None:
    wb = Workbook()

    # ---- About -------------------------------------------------------------
    ab = wb.active
    ab.title = "About"
    lines = [
        ("New Orleans 311 Service Requests, 2024-2025", True),
        ("Source: City of New Orleans open data, '311 OPCD Calls (2012-Present)', dataset 2jgv-pqrq, data.nola.gov (public domain).", False),
        ("Downloaded 2026-12-11. 188,919 requests created 1 Jan 2024 - 31 Dec 2025.", False),
        ("", False),
        ("Sheets", True),
        ("Data            - the cleaned table (one row per request), made by python/clean_data.py", False),
        ("Summary         - formula tables (COUNTIFS, AVERAGEIFS) and charts; they update if the data changes", False),
        ("Pivot_Types     - pivot table: requests by type and year", False),
        ("Pivot_Outcomes  - pivot table: outcome by request type", False),
        ("Pivot_Districts - pivot table: requests by council district and request status", False),
        ("Cleaning_Log    - every cleaning rule and how many rows it changed", False),
        ("", False),
        ("Definitions", True),
        ("days_to_close  - days from created to closed; blank when the close date is missing or earlier than the created date", False),
        ("close_quality  - 'ok' rows are the only ones used for time-to-close numbers", False),
        ("outcome        - what finally happened, in 8 groups (Resolved, Duplicate, Invalid / no action, ...)", False),
    ]
    for r, (t, bold) in enumerate(lines, 1):
        c = ab.cell(row=r, column=1)
        text(c, t)
        if bold:
            c.font = Font(bold=True, size=14 if r == 1 else 11)
    ab.column_dimensions["A"].width = 110

    # ---- Data --------------------------------------------------------------
    ws = wb.create_sheet("Data")
    header(ws, 1, COLS)
    n = 0
    with open(CLEAN, encoding="utf-8", newline="") as f:
        for r, row in enumerate(csv.DictReader(f), 2):
            for ci, col in enumerate(COLS, 1):
                v = row[col]
                cell = ws.cell(row=r, column=ci)
                if col in NUMERIC:
                    cell.value = float(v) if v not in ("",) and col == "days_to_close" else (int(v) if v else None)
                else:
                    text(cell, v) if v != "" else None
            n += 1
    last = n + 1
    widths = [16, 28, 30, 34, 12, 8, 10, 11, 8, 10, 24, 11, 18, 10]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:N{last}"

    rng = lambda col: f"Data!${col}$2:${col}${last}"   # noqa: E731
    TYPE, YEAR, MONTH, STATUS, OUTCOME, DAYS, QUAL, DIST = (
        rng("B"), rng("F"), rng("G"), rng("J"), rng("K"), rng("L"), rng("M"), rng("N"))

    # ---- Summary -----------------------------------------------------------
    sm = wb.create_sheet("Summary")
    sm["A1"] = "Summary tables (all cells are formulas over the Data sheet)"
    sm["A1"].font = Font(bold=True, size=14)

    # Table 1: top 10 types
    sm["A3"] = "1. The 10 biggest request types"
    sm["A3"].font = Font(bold=True)
    header(sm, 4, ["Request type", "Requests", "% of all", "Closed with valid date",
                   "% closed within 7 days", "Avg days to close", "Still open"])
    for i, t in enumerate(TOP_TYPES):
        r = 5 + i
        text(sm.cell(row=r, column=1), t)
        sm.cell(row=r, column=2, value=f'=COUNTIFS({TYPE},A{r})')
        sm.cell(row=r, column=3, value=f'=B{r}/COUNTA({TYPE})').number_format = "0.0%"
        sm.cell(row=r, column=4, value=f'=COUNTIFS({TYPE},A{r},{QUAL},"ok")')
        sm.cell(row=r, column=5, value=f'=COUNTIFS({TYPE},A{r},{QUAL},"ok",{DAYS},"<=7")/D{r}').number_format = "0.0%"
        sm.cell(row=r, column=6, value=f'=AVERAGEIFS({DAYS},{TYPE},A{r},{QUAL},"ok")').number_format = "0.0"
        sm.cell(row=r, column=7, value=f'=COUNTIFS({TYPE},A{r},{STATUS},"Pending")')
    tot = 15
    text(sm.cell(row=tot, column=1), "All types")
    sm.cell(row=tot, column=1).font = Font(bold=True)
    sm.cell(row=tot, column=2, value=f"=COUNTA({TYPE})")
    sm.cell(row=tot, column=3, value=f"=B{tot}/COUNTA({TYPE})").number_format = "0.0%"
    sm.cell(row=tot, column=4, value=f'=COUNTIFS({QUAL},"ok")')
    sm.cell(row=tot, column=5, value=f'=COUNTIFS({QUAL},"ok",{DAYS},"<=7")/D{tot}').number_format = "0.0%"
    sm.cell(row=tot, column=6, value=f'=AVERAGEIFS({DAYS},{QUAL},"ok")').number_format = "0.0"
    sm.cell(row=tot, column=7, value=f'=COUNTIFS({STATUS},"Pending")')

    # Table 2: month trend
    sm["A18"] = "2. Requests per month, 2024 vs 2025"
    sm["A18"].font = Font(bold=True)
    header(sm, 19, ["Month", "2024", "2025", "Change"])
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    for m in range(12):
        r = 20 + m
        text(sm.cell(row=r, column=1), months[m])
        sm.cell(row=r, column=2, value=f'=COUNTIFS({MONTH},"2024-{m+1:02d}")')
        sm.cell(row=r, column=3, value=f'=COUNTIFS({MONTH},"2025-{m+1:02d}")')
        sm.cell(row=r, column=4, value=f"=C{r}/B{r}-1").number_format = "0.0%"
    text(sm.cell(row=32, column=1), "Year")
    sm.cell(row=32, column=1).font = Font(bold=True)
    sm.cell(row=32, column=2, value="=SUM(B20:B31)")
    sm.cell(row=32, column=3, value="=SUM(C20:C31)")
    sm.cell(row=32, column=4, value="=C32/B32-1").number_format = "0.0%"

    # Table 3: outcomes
    sm["A35"] = "3. What happened to the requests"
    sm["A35"].font = Font(bold=True)
    header(sm, 36, ["Outcome", "Requests", "% of all"])
    outcomes = ["Resolved", "Invalid / no action", "Still open", "Referred elsewhere", "Duplicate",
                "Closed, no result recorded", "Needs more information", "Unknown"]
    for i, o in enumerate(outcomes):
        r = 37 + i
        text(sm.cell(row=r, column=1), o)
        sm.cell(row=r, column=2, value=f'=COUNTIFS({OUTCOME},A{r})')
        sm.cell(row=r, column=3, value=f"=B{r}/SUM($B$37:$B$44)").number_format = "0.0%"
    text(sm.cell(row=45, column=1), "Total")
    sm.cell(row=45, column=2, value="=SUM(B37:B44)")
    sm.cell(row=45, column=3, value="=SUM(C37:C44)").number_format = "0.0%"

    # Table 4: districts
    sm["A48"] = "4. Council districts"
    sm["A48"].font = Font(bold=True)
    header(sm, 49, ["District", "Requests", "% of all", "Still open", "% still open"])
    for i, d in enumerate(["A", "B", "C", "D", "E", "Unknown"]):
        r = 50 + i
        text(sm.cell(row=r, column=1), d)
        sm.cell(row=r, column=2, value=f'=COUNTIFS({DIST},A{r})')
        sm.cell(row=r, column=3, value=f"=B{r}/COUNTA({DIST})").number_format = "0.0%"
        sm.cell(row=r, column=4, value=f'=COUNTIFS({DIST},A{r},{STATUS},"Pending")')
        sm.cell(row=r, column=5, value=f"=D{r}/B{r}").number_format = "0.0%"

    for col, w in zip("ABCDEFG", [30, 11, 10, 14, 14, 12, 11]):
        sm.column_dimensions[col].width = w

    # Charts
    c1 = BarChart(); c1.type = "bar"; c1.style = 10
    c1.title = "Requests by type, 2024-2025"; c1.y_axis.title = "Requests"
    c1.add_data(Reference(sm, min_col=2, min_row=4, max_row=14), titles_from_data=True)
    c1.set_categories(Reference(sm, min_col=1, min_row=5, max_row=14))
    c1.y_axis.scaling.orientation = "minMax"; c1.x_axis.scaling.orientation = "maxMin"
    c1.legend = None; c1.height, c1.width = 9, 16
    sm.add_chart(c1, "I3")

    c2 = LineChart(); c2.title = "Requests per month"; c2.y_axis.title = "Requests"
    c2.add_data(Reference(sm, min_col=2, max_col=3, min_row=19, max_row=31), titles_from_data=True)
    c2.set_categories(Reference(sm, min_col=1, min_row=20, max_row=31))
    c2.height, c2.width = 9, 16
    sm.add_chart(c2, "I22")

    c3 = BarChart(); c3.type = "col"; c3.title = "% closed within 7 days, by type"
    c3.add_data(Reference(sm, min_col=5, min_row=4, max_row=14), titles_from_data=True)
    c3.set_categories(Reference(sm, min_col=1, min_row=5, max_row=14))
    c3.legend = None; c3.height, c3.width = 9, 16
    sm.add_chart(c3, "I41")

    # ---- Cleaning log --------------------------------------------------------
    cl = wb.create_sheet("Cleaning_Log")
    header(cl, 1, ["#", "Rule", "Rows", "Note"])
    r = 2
    for line in open(LOG, encoding="utf-8"):
        if line.startswith("| ") and not line.startswith("| #"):
            parts = [p.strip() for p in line.strip().strip("|").split("|")]
            cl.cell(row=r, column=1, value=int(parts[0]))
            text(cl.cell(row=r, column=2), parts[1])
            cl.cell(row=r, column=3, value=int(parts[2].replace(",", ""))).number_format = "#,##0"
            text(cl.cell(row=r, column=4), parts[3])
            r += 1
    for col, w in zip("ABCD", [5, 80, 12, 70]):
        cl.column_dimensions[col].width = w

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    print(f"Saved {OUT} with {n:,} data rows")


if __name__ == "__main__":
    main()
