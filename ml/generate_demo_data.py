"""وضع تجريبي باستخدام بيانات محاكاة. لا تُقرأ هذه البيانات في مسار التدريب الحقيقي."""

from calendar import monthrange
from datetime import date
from decimal import Decimal
from random import Random

import pandas as pd
from backend.config import DEMO
from backend.services.data_loader import directory
from backend.services.tariff_service import money


def generate(n=5040):
    rng = Random(42)
    price = Decimal(str(directory.refs["GEN25"]["price_per_kwh_ils"]))
    rows = []
    for i in range(n):
        if i % 24 == 0:
            size, area, ac = rng.randint(1, 8), rng.randint(60, 250), rng.randint(0, 2)
        year, month = 2023 + i % 24 // 12, i % 12 + 1
        season = ["شتاء", "ربيع", "صيف", "خريف"][month % 12 // 3]
        days = monthrange(year, month)[1]
        heat = rng.randint(1, 6) if season == "شتاء" else 0
        cool = rng.randint(2, 7) if season == "صيف" else 0
        fridge = rng.randint(6, 10)
        lighting = rng.randint(3, 7)
        kwh = (
            Decimal(
                days
                * (2000 * heat + 1500 * cool * ac + 150 * fridge + 10 * size * lighting)
            )
            / 1000
        )
        rows.append(
            dict(
                household_id=f"SIM-{i // 24}",
                period_start=date(year, month, 1),
                season=season,
                period_days=days,
                household_size=size,
                area_m2=area,
                ac_units=ac,
                home_type="شقة" if area < 150 else "منزل مستقل",
                meter_type="prepaid",
                locality_id="SIM",
                heater_w=2000,
                heater_h=heat,
                ac_w=1500,
                ac_h=cool,
                fridge_w=150,
                fridge_h=fridge,
                light_w=10,
                light_count=size,
                light_h=lighting,
                kwh=float(kwh),
                unit_price_ils=float(price),
                energy_ils=float(money(price * kwh)),
                is_synthetic=True,
                tariff="GEN25 historical scenario, before VAT",
            )
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    generate().to_excel(DEMO, index=False, freeze_panes=(1, 1))
    print("وضع تجريبي باستخدام بيانات محاكاة", DEMO)
