"""
Эцсийн загварыг notebook-гүйгээр дахин сургаж хадгалах скрипт.

    python src/train.py                       # metrics.json дахь тааруулсан параметрээр (~1–2 мин)
    python src/train.py --out /tmp/m.joblib   # өөр газар хадгалах
    python src/train.py --skip-eval           # тест үнэлгээг алгасах

Алхамууд: цэвэрлэх → 80/20 хуваалт дээр тест үнэлгээ → бүх өгөгдөл дээр сургах →
out-of-fold таамаглалаар conformal интервал тохируулах → апп-ын bundle хадгалах.
Гиперпараметрийн хайлт болон EDA, SHAP график нь notebook-д хэвээр.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.base import clone
from sklearn.ensemble import VotingRegressor
from sklearn.model_selection import KFold, cross_val_predict, train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modeling import MonoCat, MonoLGBM, MonoXGB, conformal_interval, fit_conformal, pipe  # noqa: E402
from preprocess import FEATURES, add_features, clean, load_raw  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SEED = 42
OPTION_COLS = ["fuel", "gearbox", "steering", "drive", "body", "color", "interior",
               "condition", "leasing", "city", "district"]
LISTING_COLS = ["brand", "model", "year", "import_year", "mileage", "engine", "fuel", "body", "drive",
                "color", "city", "district", "price", "url"]


def build_ensemble(best_params):
    xgb = MonoXGB(random_state=SEED, n_jobs=1, **best_params["XGBoost"])
    lgbm = MonoLGBM(random_state=SEED, verbose=-1, subsample_freq=1, n_jobs=1, **best_params["LightGBM"])
    cat = MonoCat(random_seed=SEED, verbose=0, thread_count=1, allow_writing_files=False, **best_params["CatBoost"])
    return VotingRegressor([("XGBoost", pipe(xgb)), ("LightGBM", pipe(lgbm)), ("CatBoost", pipe(cat, cat=True))])


def counts(df):
    return df.brand.value_counts().to_dict(), (df.brand + " " + df.model).value_counts().to_dict()


def evaluate(model, df):
    train_df, test_df = train_test_split(df, test_size=0.2, random_state=SEED)
    bc, mc = counts(train_df)
    Xtr = add_features(train_df, bc, mc)[FEATURES]
    Xte = add_features(test_df, bc, mc)[FEATURES]
    m = clone(model).fit(Xtr, np.log(train_df.price.values))
    y, p = test_df.price.values, np.exp(m.predict(Xte))
    ape = np.abs(p - y) / y * 100
    return {"R2": float(1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()),
            "MAE (сая ₮)": float(np.abs(p - y).mean() / 1e6),
            "MAPE %": float(ape.mean()), "Медиан APE %": float(np.median(ape))}


def car_defaults(df):
    """Загвар бүрийн түгээмэл үзүүлэлт (апп-ын анхны утга). Бодит зар байхгүй талбарыг брэндийн, тэр ч байхгүй бол
    нийт зарын түгээмэл утгаар нөхнө."""
    mode = lambda s: s.mode().iloc[0] if s.notna().any() else None  # noqa: E731
    how = {"engine": "median", "doors": "median", **dict.fromkeys(["body", "drive", "fuel", "steering"], mode)}
    cars = df.assign(car=df.brand + " " + df.model)
    out, brand = cars.groupby("car").agg(how), df.groupby("brand").agg(how)
    owner = cars.groupby("car").brand.first()
    for c in how:
        whole = df[c].median() if how[c] == "median" else mode(df[c])
        out[c] = out[c].fillna(owner.map(brand[c])).fillna(whole)
    return out.to_dict("index")


def build_bundle(model, df, model_name):
    bc, mc = counts(df)
    X = add_features(df, bc, mc)[FEATURES]
    y = np.log(df.price.values)
    cv5 = KFold(5, shuffle=True, random_state=SEED)
    final = clone(model).fit(X, y)
    oof = cross_val_predict(clone(model), X, y, cv=cv5, n_jobs=-1)
    conf = fit_conformal(oof, y, alpha=0.2, n_bins=4)

    options = {c: sorted(df[c].dropna().unique().tolist()) for c in OPTION_COLS}
    options["brand_models"] = {b: sorted(g.model.unique().tolist()) for b, g in df.groupby("brand")}
    defaults = car_defaults(df)
    listings = df[LISTING_COLS].copy()
    listings["pred"] = np.exp(oof)
    listings["low"], listings["high"] = conformal_interval(oof, conf)
    return {"model": final, "conformal": conf, "brand_counts": bc, "model_counts": mc,
            "options": options, "defaults": defaults, "listings": listings, "model_name": model_name}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default=ROOT / "data" / "unegui_cars.xlsx", type=Path)
    ap.add_argument("--params", default=ROOT / "models" / "metrics.json", type=Path,
                    help="best_params агуулсан JSON (notebook үүсгэнэ)")
    ap.add_argument("--out", default=ROOT / "models" / "car_price_model.joblib", type=Path)
    ap.add_argument("--skip-eval", action="store_true")
    a = ap.parse_args(argv)

    t0 = time.time()
    df = clean(load_raw(a.data))
    print(f"Өгөгдөл: {len(df)} мөр | цэвэрлэгээ: {df.attrs.get('clean_log')}")
    best_params = json.loads(a.params.read_text(encoding="utf-8"))["best_params"]
    model = build_ensemble(best_params)

    test_metrics = None
    if not a.skip_eval:
        test_metrics = evaluate(model, df)
        print("Тест (80/20):", {k: round(v, 3) for k, v in test_metrics.items()})

    bundle = build_bundle(model, df, "Ансамбль (Voting)")
    if test_metrics:
        bundle.update(test_metrics=test_metrics, mape=test_metrics["MAPE %"])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, a.out)
    print(f"Хадгалсан: {a.out}  ({time.time() - t0:.0f} сек)")


if __name__ == "__main__":
    main()
