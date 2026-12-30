import json
from decimal import Decimal
from backend.config import MODELS
from backend.services.data_loader import directory


def status(demo=False):
    base = MODELS / ("demo" if demo else "real")
    if (demo or directory.count >= 100) and base.with_suffix(".joblib").exists():
        try:
            data = json.loads(base.with_suffix(".json").read_text(encoding="utf8"))
            if data["target"] == "kwh" and data["demo"] == demo:
                return data
        except (KeyError, ValueError, OSError):
            pass
    return dict(
        ready=False,
        records=0 if demo else directory.count,
        metrics={},
        message="شغّل توليد وتدريب العرض التعليمي أولًا"
        if demo
        else "لا تتوفر بيانات كافية لتدريب النموذج أو لم يُدرّب بعد. أضف فواتير فلسطينية فعلية أو استخدم تقدير الأجهزة.",
    )


def predict(q):
    info = status(q.demo)
    if not info["ready"]:
        raise ValueError(info["message"])
    import joblib
    import pandas as pd
    from .preprocessing import features

    data = q.model_dump()
    data["meter_type"] = q.meter
    model = joblib.load(MODELS / ("demo.joblib" if q.demo else "real.joblib"))
    value = model.predict(features(pd.DataFrame([data])))[0]
    return Decimal(str(max(0, value))), info["version"]
