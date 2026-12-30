from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from backend.schemas import Tier
from .data_loader import directory


def money(amount):
    if amount is not None:
        return str(amount.quantize(Decimal(".01"), rounding=ROUND_HALF_UP))


def validate_tiers(rows):
    if not rows or rows[-1].end is not None:
        raise ValueError("أدخل الشرائح كاملة واترك نهاية الشريحة الأخيرة فارغة")
    expected = 0
    for row in rows:
        if row.start != expected or (row.end is not None and row.end <= row.start):
            raise ValueError("يجب أن تبدأ الشرائح من صفر وتتابع دون تداخل أو فجوات")
        expected = row.end


def tier_cost(kwh, rows):
    validate_tiers(rows)
    return sum(
        max(0, min(kwh, t.end if t.end is not None else kwh) - t.start) * t.price
        for t in rows
    )


class Bill:
    def __init__(self, q, place):
        self.vat, self.fees, self.inclusive = q.vat, q.fees, q.inclusive
        self.price, self.rows = None, []
        self.notices = []
        if place and place["governorate"].startswith("طوباس"):
            self.notices.append(
                "تحقق من مزوّدك إن كانت تعرفة الأغوار الخاصة تنطبق عليك."
            )
        self.info = {"source_name": "إدخال يدوي", "meter_type": q.meter}
        if q.tariff in ("reference", "verified"):
            start = date(q.year, q.month, 1)
            end = start + timedelta(days=q.period_days - 1)
            if q.tariff == "reference":
                rate = directory.ref(place, q.meter)
                if rate:
                    self.notices.append(
                        "هذه تعرفة مرجعية منشورة عام 2025. يرجى التحقق من السعر الحالي لدى مزوّد الكهرباء."
                    )
            else:
                rate = directory.verified(
                    place, q.meter, q.provider, start.isoformat(), end.isoformat()
                )
            if rate:
                self.info = rate.copy()
                self.inclusive = rate["vat_included"]
                self.rows = [Tier(**row) for row in rate.get("tiers", [])]
                if rate.get("price_per_kwh_ils") and not self.rows:
                    self.price = Decimal(str(rate["price_per_kwh_ils"]))
                if rate.get("vat_rate") is not None:
                    self.vat = Decimal(str(rate["vat_rate"]))
                if rate.get("fixed_monthly_fee") is not None:
                    self.fees = Decimal(str(rate["fixed_monthly_fee"]))
        elif q.tariff == "tiers":
            if q.meter != "postpaid":
                raise ValueError("اختر فاتورة شهرية لحساب الشرائح")
            validate_tiers(q.tiers)
            self.rows = q.tiers
            self.info["tiers"] = [t.model_dump(mode="json") for t in self.rows]
        elif q.meter != "postpaid" and q.price is not None:
            self.price = q.price / (100 if q.unit == "agorot" else 1)
        self.available = bool(self.rows or self.price)
        self.info.update(
            vat_included=self.inclusive,
            vat_rate=self.vat,
            price_per_kwh_ils=self.price,
            fixed_monthly_fee=self.fees,
        )
        if not self.available:
            self.notices.append(
                "أدخل شرائح المزوّد الشهرية."
                if q.meter == "postpaid"
                else "لا توجد تعرفة مؤكدة لهذه المنطقة. أدخل سعر مزوّد الكهرباء."
            )
        elif self.fees is None or (not self.inclusive and self.vat is None):
            self.notices.append(
                "التكلفة المعروضة للطاقة فقط. أكمل الضريبة والرسوم لتأكيد الفاتورة."
            )

    def energy(self, kwh):
        if self.rows:
            return tier_cost(kwh, self.rows)
        if self.price is not None:
            return kwh * self.price

    def difference(self, high, low):
        if self.available:
            return money(self.energy(high) - self.energy(low))

    def calculate(self, kwh, credit):
        energy, tax, total = self.energy(kwh), None, None
        if energy is not None:
            if self.vat is not None:
                tax = energy * self.vat / (100 + self.vat if self.inclusive else 100)
            if self.fees is not None and (self.inclusive or tax is not None):
                total = energy + (0 if self.inclusive else tax) + self.fees - credit
        return dict(
            energy=money(energy),
            tax=money(tax),
            total=money(total),
            fees=money(self.fees),
            price=self.price,
            tariff=self.info,
            notices=self.notices,
        )
