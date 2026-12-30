import argparse
import hashlib
import json
from datetime import datetime, timezone

import joblib
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor
from backend.config import MODELS
from .preprocessing import CAT, NUM, FEATURES, clean, load, features, outliers


def split(d, grouped=False):
    if grouped:
        a, b = next(
            GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42).split(
                d, groups=d.household_id
            )
        )
        return d.iloc[a], d.iloc[b]
    dates = sorted(d.period_start.unique())
    cutoff = dates[int(0.8 * len(dates))]
    return d[d.end <= cutoff], d[d.period_start >= cutoff]


def pipeline(model):
    nums = make_pipeline(
        SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler()
    )
    cats = make_pipeline(
        SimpleImputer(
            strategy="constant", fill_value="unknown", keep_empty_features=True
        ),
        OneHotEncoder(handle_unknown="ignore", sparse_output=False),
    )
    return make_pipeline(
        ColumnTransformer([("numeric", nums, NUM), ("categories", cats, CAT)]), model
    )


def evaluate(model, test):
    y = test.kwh
    pred = np.maximum(0, model.predict(features(test)))
    mse = mean_squared_error(y, pred)
    return dict(
        MAE=mean_absolute_error(y, pred),
        MSE=mse,
        RMSE=float(np.sqrt(mse)),
        R2=r2_score(y, pred) if y.nunique() > 1 else None,
    )


def candidates():
    return [
        DummyRegressor(),
        LinearRegression(),
        Ridge(),
        DecisionTreeRegressor(max_depth=8, random_state=42),
        RandomForestRegressor(n_estimators=80, min_samples_leaf=2, random_state=42),
        GradientBoostingRegressor(random_state=42),
    ]


def train(d, demo=False, grouped=False, save=True):
    if not demo and "is_synthetic" in d:
        raise ValueError("بيانات المحاكاة لا تصلح للتدريب الحقيقي")
    method = "household" if grouped else "temporal"
    failure = dict(
        ready=False, records=len(d), message="لا تتوفر بيانات كافية لتدريب النموذج"
    )
    if (
        len(d) < 100
        or d.period_start.dt.to_period("M").nunique() < 6
        or d.household_id.nunique() < 5
        or d.kwh.nunique() < 2
    ):
        return failure
    fit, test = split(d, grouped)
    if len(fit) < 60 or len(test) < 10 or fit.kwh.nunique() < 2:
        return failure
    models = candidates()
    scores = {}
    for model in models:
        estimator = pipeline(model).fit(features(fit), fit.kwh)
        scores[type(model).__name__] = evaluate(estimator, test)
    winner = min(scores, key=lambda name: scores[name]["MAE"])
    metadata = dict(
        ready=True,
        demo=demo,
        model=winner,
        records=len(d),
        train_records=len(fit),
        test_records=len(test),
        features=FEATURES,
        target="kwh",
        metrics=scores,
        validation=method,
        trained=datetime.now(timezone.utc).isoformat(),
        outliers=len(outliers(d)),
        version=hashlib.sha256(d.to_csv(index=False).encode()).hexdigest()[:16],
        limitations="عرض محاكاة تعليمي فقط"
        if demo
        else "مقارنة على عينة تحقق واحدة، تتأثر بتمثيل الأسر والفترات",
    )
    if save:
        path = MODELS / ("demo" if demo else "real")
        final = next(model for model in models if type(model).__name__ == winner)
        joblib.dump(
            pipeline(final).fit(features(d), d.kwh), path.with_suffix(".joblib")
        )
        path.with_suffix(".json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf8"
        )
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--grouped", action="store_true")
    args = parser.parse_args()
    print(train(clean(load(args.demo), args.demo), args.demo, args.grouped))
