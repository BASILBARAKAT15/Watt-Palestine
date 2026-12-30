import numpy as np
import pandas as pd

from backend.config import BOOK, DEMO
from backend.services.data_loader import BILLS, directory

NUM = "period_days area_m2 rooms household_size ac_units appliances month".split()
CAT = "locality_id provider meter_type home_type heating_type water_heater solar_panels".split()
FEATURES = NUM + CAT


def load(demo=False):
    if demo:
        df = pd.read_excel(DEMO, dtype={"locality_id": str})
        if not df.is_synthetic.eq(True).all():
            raise ValueError("بيانات العرض غير معزولة")
        return df
    if not BOOK.exists() or any("PS_Bills" in e for e in directory.errors):
        return pd.DataFrame(columns=BILLS)
    df = pd.read_excel(
        BOOK, sheet_name="PS_Bills", header=5, dtype={"locality_id": str}
    )
    if "is_synthetic" in df or list(df.columns[1:21]) != BILLS:
        raise ValueError("راجع أعمدة الفواتير الحقيقية")
    return df[BILLS].dropna(how="all")


def features(df):
    x = df.reindex(columns=FEATURES).copy()
    for key in NUM:
        x[key] = pd.to_numeric(x[key], errors="coerce").astype(float)
        x.loc[~np.isfinite(x[key]) | (x[key] < 0), key] = np.nan
    for key in CAT:
        series = x[key].astype("string").str.strip().str.lower().replace("", pd.NA)
        if key in ("water_heater", "solar_panels"):
            series = series.replace(
                dict.fromkeys(["نعم", "1", "1.0", "yes"], "true")
            ).replace(dict.fromkeys(["لا", "0", "0.0", "no"], "false"))
        if key == "meter_type":
            series = series.replace(
                {"مسبق الدفع": "prepaid", "فاتورة شهرية": "postpaid", "أخرى": "other"}
            )
        x[key] = series.to_numpy(dtype=object, na_value=np.nan)
    return x


def clean(raw, demo=False):
    d = raw.drop_duplicates().copy()
    d["period_start"] = pd.to_datetime(d.period_start, errors="coerce", format="mixed")
    d["household_id"] = d.household_id.astype("string").str.strip().replace("", pd.NA)
    d["period_days"] = pd.to_numeric(d.period_days, errors="coerce")
    d["kwh"] = pd.to_numeric(d.kwh, errors="coerce")
    d = d.dropna(subset=["household_id", "period_start", "kwh"])
    d = d[d.kwh.between(0, 1e10) & d.period_days.isin([28, 29, 30, 31])].copy()
    d["month"] = d.period_start.dt.month
    d["end"] = d.period_start + pd.to_timedelta(d.period_days, unit="D")
    if not demo:
        d = d[d.locality_id.isin(directory.places) & (d.end <= pd.Timestamp.today())]
    return d.drop_duplicates(["household_id", "period_start"], keep=False).sort_values(
        "period_start"
    )


def outliers(d):
    low, high = d.kwh.quantile([0.25, 0.75])
    return d[~d.kwh.between(low - 1.5 * (high - low), high + 1.5 * (high - low))]
