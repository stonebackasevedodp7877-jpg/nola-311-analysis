"""Step 2 of the Excel workbook: add pivot tables with LibreOffice, recalculate, save.

Usage (LibreOffice must be installed; Python needs the 'uno' module that ships with it):
    soffice --headless --invisible --accept="socket,host=localhost,port=2002;urp;" &
    python3 python/add_pivots_libreoffice.py
Input : excel/_stage1.xlsx      Output: excel/NOLA_311_Analysis.xlsx
"""
import os
import time

import uno
from com.sun.star.beans import PropertyValue
from com.sun.star.sheet.DataPilotFieldOrientation import COLUMN, DATA, ROW
from com.sun.star.sheet.GeneralFunction import COUNT
from com.sun.star.table import CellAddress

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "excel", "_stage1.xlsx")
DST = os.path.join(ROOT, "excel", "NOLA_311_Analysis.xlsx")

# Data sheet columns (0-based): B type=1, F year=5, J status=9, K outcome=10, N district=13
PIVOTS = [
    ("Pivot_Types", "Requests by type and year", 1, 5),
    ("Pivot_Outcomes", "Outcome by request type", 1, 10),
    ("Pivot_Districts", "Requests by council district and request status", 13, 9),
]


def prop(name, value):
    p = PropertyValue(); p.Name, p.Value = name, value
    return p


def connect():
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
    for _ in range(30):
        try:
            return resolver.resolve("uno:socket,host=localhost,port=2002;urp;StarOffice.ComponentContext")
        except Exception:
            time.sleep(1)
    raise SystemExit("Could not reach LibreOffice on port 2002")


def main() -> None:
    ctx = connect()
    desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
    doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(SRC), "_blank", 0, (prop("Hidden", True),))
    sheets = doc.Sheets
    data = sheets.getByName("Data")
    cur = data.createCursor(); cur.gotoEndOfUsedArea(False)
    last_row = cur.RangeAddress.EndRow
    src_range = data.getCellRangeByPosition(0, 0, 13, last_row).RangeAddress

    for i, (name, title, row_col, col_col) in enumerate(PIVOTS):
        sheets.insertNewByName(name, 2 + i)
        sh = sheets.getByName(name)
        sh.getCellByPosition(0, 0).String = title + " (pivot table over the Data sheet)"
        tables = sh.DataPilotTables
        desc = tables.createDataPilotDescriptor()
        desc.SourceRange = src_range
        fields = desc.DataPilotFields
        fields.getByIndex(row_col).Orientation = ROW
        fields.getByIndex(col_col).Orientation = COLUMN
        df = fields.getByIndex(0)                       # count of service_request
        df.Orientation = DATA
        df.Function = COUNT
        out = CellAddress(); out.Sheet = 2 + i; out.Column = 0; out.Row = 2
        tables.insertNewByName(name.lower(), out, desc)

    doc.calculateAll()
    doc.storeToURL(uno.systemPathToFileUrl(DST), (prop("FilterName", "Calc MS Excel 2007 XML"),))
    doc.close(True)
    print("Saved", DST)


if __name__ == "__main__":
    main()
