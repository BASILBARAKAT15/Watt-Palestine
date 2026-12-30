import json
import re
import unicodedata
from datetime import date
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from backend.config import BOOK, RATES

BILLS = (
    "household_id period_start locality_id provider meter_type kwh bill_ils period_days "
    "unit_price_ils vat_rate fees_ils area_m2 home_type rooms household_size heating_type "
    "ac_units water_heater solar_panels appliances"
).split()
PLACES = "id governorate name english region source code reference status label name_status".split()
HEADERS = {
    "PS_Localities": "معرّف الموقع|المحافظة|التجمّع|الاسم الإنجليزي|المنطقة|دليل الأسماء|رمز المرجع|شيكل لكل kWh|حالة السعر|اختيار الحاسبة|الاسم العربي".split(
        "|"
    ),
    "PS_Tariffs": "رمز المرجع|نطاق السعر المرجعي|نوع العداد|شيكل لكل kWh|حالة الضريبة|تاريخ النشر|المصدر".split(
        "|"
    ),
    "PS_Bills": BILLS,
}


def normalize(s):
    return re.sub(
        r"[\sـ\u064b-\u065f\u0670]", "", unicodedata.normalize("NFKC", s).lower()
    ).translate(str.maketrans("إأآٱ", "اااا"))


def check(sheet):
    names = HEADERS[sheet.title]
    if [str(c.value).strip() for c in sheet[6][1 : len(names) + 1]] != names:
        raise ValueError("أعمدة غير صالحة في " + sheet.title)


class Directory:
    def __init__(self, path=BOOK):
        self.places, self.refs, self.errors, self.count = {}, {}, [], 0
        self.rates = json.loads(RATES.read_text(encoding="utf8"))
        try:
            book = load_workbook(path)
        except (OSError, BadZipFile, InvalidFileException, ValueError, KeyError):
            self.errors.append("تعذّر فتح Watt_Palestine.xlsx، الحساب اليدوي متاح")
            return
        for key, reader in zip(HEADERS, (self.locations, self.tariffs, self.bills)):
            try:
                check(book[key])
                reader(book[key])
            except (KeyError, ValueError, TypeError):
                self.errors.append("راجع الورقة والأعمدة والبيانات في " + key)
        book.close()
        for p in self.places.values():
            p["reference"] = (self.ref(p, "prepaid") or {}).get("price_per_kwh_ils")

    def locations(self, sheet):
        locations = {}
        for row in sheet.iter_rows(min_row=7, min_col=2, max_col=12, values_only=True):
            if not any(row):
                continue
            p = dict(
                zip(PLACES, (str(x).strip() if x is not None else "" for x in row))
            )
            if not all(p[k] for k in PLACES[:5]) or p["id"] in locations:
                raise ValueError()
            locations[p["id"]] = p
        self.places = locations

    def tariffs(self, sheet):
        for cells in sheet.iter_rows(min_row=7, min_col=2, max_col=8):
            code, _, meter, price, tax, published, source = cells
            if not code.value:
                break
            if not (
                meter.value == "مسبق الدفع"
                and tax.value == "غير مشمولة"
                and isinstance(price.value, (int, float))
                and price.value > 0
                and isinstance(published.value, date)
                and source.hyperlink
            ):
                raise ValueError()
            self.refs[code.value] = dict(
                tariff_id=code.value,
                price_per_kwh_ils=price.value,
                publication_date=published.value.isoformat()[:10],
                source_url=source.hyperlink.target,
                source_name=source.value,
                meter_type="prepaid",
                vat_included=False,
                verification_status="historical",
                tiers=[],
            )

    def bills(self, sheet):
        self.count = sum(
            any(v is not None for v in row)
            for row in sheet.iter_rows(
                min_row=7, min_col=2, max_col=21, values_only=True
            )
        )

    def ref(self, p, meter):
        if (
            not p
            or p["code"] == "CHECK"
            or p["region"] == "قطاع غزة"
            or p["governorate"] == "القدس"
        ):
            return None
        if meter == "prepaid":
            return self.refs.get(p["code"])
        if meter == "postpaid" and p["code"] == "GEN25":
            return next((r for r in self.rates if r["tariff_id"] == "POST25"), None)

    def verified(self, p, meter, provider, start, end):
        if not p or p["code"] == "CHECK":
            return None
        matches = []
        for r in self.rates:
            if (
                r["verification_status"] != "verified"
                or r["meter_type"] != meter
                or r["customer_category"] != "residential"
                or not r["effective_from"]
                or r["effective_from"] > start
                or (r["effective_until"] or "9999") < end
            ):
                continue
            if not (r["locality_id"] or r["governorate"]):
                continue
            scope = [
                ("locality_id", p["id"]),
                ("governorate", p["governorate"]),
                ("electricity_provider", provider),
            ]
            if all(not r[k] or r[k] == value for k, value in scope):
                matches.append(r)
        return max(
            matches,
            key=lambda r: (
                bool(r["locality_id"]),
                bool(r["electricity_provider"]),
                r["effective_from"],
            ),
            default=None,
        )


directory = Directory()
