"""Хадгалсан загвараар машины үнийг таамаглах, интервал гаргах, тайлбарлах."""
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from modeling import conformal_interval, shap_values
from preprocess import FEATURES, LABELS, add_features

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "car_price_model.joblib"


@lru_cache(maxsize=1)
def load_bundle(path=MODEL_PATH):
    return joblib.load(path)


def build_row(car: dict, bundle) -> dict:
    """Өгөгдөөгүй талбарыг тухайн загварын түгээмэл утгаар нөхнө."""
    d = bundle["defaults"].get(f"{car['brand']} {car['model']}", {})
    get = lambda k, fallback: car[k] if car.get(k) is not None else (d.get(k) if d.get(k) is not None else fallback)
    return {
        "brand": car["brand"], "model": car["model"],
        "year": int(car["year"]), "import_year": int(car.get("import_year") or car["year"]),
        "mileage": car.get("mileage", np.nan),
        "engine": get("engine", np.nan), "fuel": get("fuel", "Бензин"),
        "gearbox": car.get("gearbox") or "Автомат", "steering": get("steering", "Буруу"),
        "drive": get("drive", "Бүх дугуй 4WD"), "body": get("body", "Суудлын тэрэг"),
        "doors": get("doors", 5), "color": car.get("color") or "Цагаан",
        "interior": car.get("interior") or "Хар", "condition": car.get("condition") or "Тодорхойгүй",
        "leasing": car.get("leasing") or "Тодорхойгүй", "city": car.get("city") or "Улаанбаатар",
        "district": car.get("district") or "Хан-Уул",
    }


def to_features(cars, bundle):
    rows = [build_row(c, bundle) for c in cars]
    return add_features(pd.DataFrame(rows), bundle["brand_counts"], bundle["model_counts"])[FEATURES]


def predict_many(cars, bundle=None):
    """Олон машиныг нэг дор таамаглах → DataFrame(price, low, high)."""
    b = bundle or load_bundle()
    pred_log = b["model"].predict(to_features(cars, b))
    low, high = conformal_interval(pred_log, b["conformal"])
    return pd.DataFrame({"price": np.exp(pred_log), "low": low, "high": high})


def predict_price(car: dict, bundle=None):
    b = bundle or load_bundle()
    r = predict_many([car], b).iloc[0]
    key = f"{car['brand']} {car['model']}"
    return {"price": float(r.price), "low": float(r.low), "high": float(r.high),
            "known_model": b["model_counts"].get(key, 0) >= 3}


def explain(car: dict, bundle=None, top=7):
    """SHAP задаргаа: суурь үнээс эхлээд шинж чанар бүр үнийг хэдэн ₮-өөр өөрчилснийг
    дараалан тооцно. Буцаах: (base_price, [(нэр, ₮ өөрчлөлт, log SHAP)], final_price)."""
    b = bundle or load_bundle()
    sv, base = shap_values(b["model"], to_features([car], b))
    contrib = sv.iloc[0].rename(LABELS)
    order = contrib.reindex(contrib.abs().sort_values(ascending=False).index)
    shown = order.iloc[:top].copy()
    rest = order.iloc[top:].sum()
    if abs(rest) > 1e-6:
        shown["Бусад шинж чанар"] = rest
    cur, steps = float(base[0]), []
    for name, v in shown.items():
        steps.append((name, float(np.exp(cur + v) - np.exp(cur)), float(v)))
        cur += v
    return float(np.exp(base[0])), steps, float(np.exp(cur))


def similar_listings(car: dict, bundle=None, year_window=2, n=12):
    """Өгөгдөл дэх ижил загвартай, ойролцоо онтой зарууд."""
    b = bundle or load_bundle()
    L = b["listings"]
    m = (L.brand == car["brand"]) & (L.model == car["model"])
    near = L[m & (L.year.sub(int(car["year"])).abs() <= year_window)]
    if len(near) < 3:
        near = L[m]
    if len(near) < 3:
        near = L[(L.brand == car["brand"]) & (L.year.sub(int(car["year"])).abs() <= year_window)]
    near = near.assign(_d=(near.year - int(car["year"])).abs() * 50_000
                       + (near.mileage.fillna(near.mileage.median()) - (car.get("mileage") or 0)).abs())
    return near.sort_values("_d").drop(columns="_d").head(n)
