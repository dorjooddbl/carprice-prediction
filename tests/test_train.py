import json

import numpy as np

from preprocess import FEATURES, add_features, clean, load_raw
from train import ROOT, build_ensemble


def test_ensemble_trains_on_small_sample():
    df = clean(load_raw(ROOT / "data" / "unegui_cars.xlsx")).sample(200, random_state=0)
    params = json.loads((ROOT / "models" / "metrics.json").read_text(encoding="utf-8"))["best_params"]
    params = {k: {**v, **({"n_estimators": 50} if "n_estimators" in v else {"iterations": 50})} for k, v in params.items()}
    X = add_features(df)[FEATURES]
    m = build_ensemble(params).fit(X, np.log(df.price.values))
    assert np.isfinite(m.predict(X)).all()


def test_catboost_is_unbiased_and_survives_saving(tmp_path):
    """Monotonic CatBoost бүх үнийг ~16% доогуур гаргадаг байсан. Засвар нь хадгалсан файлд хамт үлдэх ёстой."""
    import joblib

    from modeling import shap_values
    df = clean(load_raw(ROOT / "data" / "unegui_cars.xlsx")).sample(500, random_state=0)
    params = json.loads((ROOT / "models" / "metrics.json").read_text(encoding="utf-8"))["best_params"]
    X, y = add_features(df)[FEATURES], np.log(df.price.values)
    cat = build_ensemble({**params, "CatBoost": {**params["CatBoost"], "iterations": 200}}).estimators[2][1].fit(X, y)
    joblib.dump(cat, tmp_path / "m.joblib")
    m = joblib.load(tmp_path / "m.joblib")
    assert abs(np.mean(m.predict(X) - y)) < 1e-6
    vals, base = shap_values(m, X[:20])
    assert np.allclose(vals.sum(axis=1) + base, m.predict(X[:20]))
    steps = [m.predict(X.assign(log_mileage=np.log1p(km))) for km in range(0, 400_001, 40_000)]
    assert np.diff(steps, axis=0).max() < 0.005  # тоон бөөрөнхийлөлтөөс (~0.1%) илүү өсөх ёсгүй


def test_defaults_are_complete():
    from train import car_defaults
    d = car_defaults(clean(load_raw(ROOT / "data" / "unegui_cars.xlsx")))
    assert all(v is not None and v == v for car in d.values() for v in car.values())
    assert d["Audi A4"]["body"] == d["BMW 3-сери"]["body"] == "Суудлын тэрэг"
