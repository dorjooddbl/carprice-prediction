import numpy as np
import pandas as pd

from preprocess import FEATURES, REF_YEAR, add_features, clean


def raw(**over):
    row = {"ad_id": 1, "brand": "Toyota", "model": "Prius 41", "price": 30e6, "year": 2014,
           "import_year": 2020, "mileage": 150_000.0, "engine": 1.8, "fuel": "Хайбрид",
           "condition": None, "leasing": None, "district": None}
    row.update(over)
    return pd.DataFrame([row])


def test_duplicates_removed():
    df = pd.concat([raw(), raw()])
    assert len(clean(df)) == 1


def test_unknown_brand_dropped_but_luxgen_recovered():
    df = pd.concat([raw(ad_id=1, brand=None, model="Бусад"), raw(ad_id=2, brand=None, model="Luxgen U7")])
    out = clean(df)
    assert out.brand.tolist() == ["Luxgen"]


def test_mileage_in_thousands_is_fixed():
    assert clean(raw(mileage=97.0)).mileage.iloc[0] == 97_000


def test_mileage_too_high_becomes_nan():
    assert np.isnan(clean(raw(mileage=5_000_000.0)).mileage.iloc[0])


def test_zero_mileage_old_car_becomes_nan():
    assert np.isnan(clean(raw(mileage=0.0)).mileage.iloc[0])


def test_zero_mileage_new_car_kept():
    assert clean(raw(year=REF_YEAR, import_year=REF_YEAR, mileage=0.0)).mileage.iloc[0] == 0


def test_ev_engine_set_to_zero():
    assert clean(raw(fuel="Цахилгаан", engine=np.nan)).engine.iloc[0] == 0


def test_import_year_not_before_year():
    assert clean(raw(year=2018, import_year=2015)).import_year.iloc[0] == 2018


def test_missing_categories_filled():
    out = clean(raw())
    assert out.condition.iloc[0] == "Тодорхойгүй"
    assert out.district.iloc[0] == "Хөдөө орон нутаг"


def test_add_features_columns_and_rare_model():
    df = clean(raw())
    df["city"], df["color"], df["doors"] = "Улаанбаатар", "Цагаан", 5
    for c in ["gearbox", "steering", "drive", "body", "interior"]:
        df[c] = "x"
    out = add_features(df, brand_counts={"Toyota": 100}, model_counts={})
    assert set(FEATURES) <= set(out.columns)
    assert out.age.iloc[0] == REF_YEAR - 2014
    assert out.car_model.iloc[0] == "Toyota (бусад загвар)"
