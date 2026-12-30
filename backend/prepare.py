"""Validate the installation and build an independent tariff reference workbook."""

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from backend.config import BOOK, DATA, WEB
from backend.services.data_loader import directory
from backend.database import init


def update():
    path = DATA / "processed/Watt_Palestine_Updated.xlsx"
    path.parent.mkdir(exist_ok=True)
    book = load_workbook(BOOK)
    title = "PS_Historical"
    if title in book:
        raise ValueError("يوجد جدول تاريخي مسبق في المصدر")
    sheet = book.create_sheet(title, 0)
    sheet.sheet_view.rightToLeft = True
    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = "B5"
    for col, width in enumerate([18, 24, 18, 18, 21, 23, 58, 58], 1):
        sheet.column_dimensions[get_column_letter(col)].width = width
    sheet.merge_cells("A1:H1")
    sheet["A1"] = "واط فلسطين | مراجع منزلية تاريخية لعام 2025 قبل الضريبة"
    sheet.merge_cells("A2:H2")
    sheet["A2"] = (
        "تاريخ النشر مستقل عن النفاذ. لا يوجد تأكيد للسريان الحالي. الحدود تراكمية، والشريحة الأخيرة مفتوحة."
    )
    sheet.append([])
    sheet.append(
        [
            "الرمز",
            "العداد",
            "بعد kWh",
            "حتى kWh",
            "شيكل لكل kWh",
            "تاريخ النشر",
            "المصدر",
            "الرابط",
        ]
    )
    for r in directory.rates:
        for tier in r["tiers"] or [
            dict(start=0, end=None, price=r["price_per_kwh_ils"])
        ]:
            sheet.append(
                [
                    r["tariff_id"],
                    "مسبق الدفع" if r["meter_type"] == "prepaid" else "فاتورة شهرية",
                    tier["start"],
                    tier["end"],
                    tier["price"],
                    r["publication_date"] or "غير محدد",
                    r["source_name"],
                    r["source_url"],
                ]
            )
            sheet.cell(sheet.max_row, 5).number_format = "0.0000"
            sheet.cell(sheet.max_row, 8).hyperlink = r["source_url"]
    for i, row in enumerate(sheet.rows, 1):
        sheet.row_dimensions[i].height = 42
        for c in row:
            c.fill = PatternFill(
                "solid",
                fgColor="132B65"
                if i == 1
                else "235AF1"
                if i == 4
                else "EFF5FF"
                if i % 2 == 0
                else "FFFFFF",
            )
            c.font = Font(
                name="Arial",
                size=15 if i == 1 else 11,
                bold=i in (1, 4),
                color="FFFFFF" if i in (1, 4) else "132B65",
            )
            c.alignment = Alignment(
                vertical="center", horizontal="right", wrap_text=True
            )
    book.active = 0
    book.save(path)
    book.close()


if __name__ == "__main__":
    for f in (
        "index.html",
        "app.js",
        "charts.js",
        "icons.js",
        "style.css",
        "assets/fonts/Cairo.ttf",
        "assets/house.svg",
    ):
        if not (WEB / f).is_file():
            raise FileNotFoundError(f)
    init()
    print(len(directory.places), "locations,", directory.count, "bills")
    if directory.errors:
        print(*directory.errors, sep="\n")
    elif not (DATA / "processed/Watt_Palestine_Updated.xlsx").exists():
        update()
