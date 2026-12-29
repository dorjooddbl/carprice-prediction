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
    assert clean(raw(brand="Nissan", model="Leaf", fuel="Цахилгаан", engine=np.nan)).engine.iloc[0] == 0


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


def test_guessed_values_are_not_learned():
    """Зарт бичээгүй, таамгаар нөхсөн утгыг хоосолж, кузовыг ижил загварын бодит зараас авна."""
    from preprocess import GUESSED
    base = dict(color="Хар", interior="Хар", steering="Буруу", doors=5, drive="Бүх дугуй 4WD", city="Улаанбаатар", gearbox="Автомат")
    every = "Хүрдний байрлал; Хөтлөгч; Төрөл; Хаалга; Гадна өнгө; Дотор өнгө"
    df = pd.concat([
        raw(ad_id=1, brand="BMW", model="3-сери", body="Суудлын тэрэг", **{**base, "drive": "Хойноо RWD"}, **{GUESSED: None}),
        raw(ad_id=2, brand="BMW", model="3-сери", body="Жийп", **base, **{GUESSED: every}),
        raw(ad_id=3, brand="Audi", model="A4", body="Жийп", **base, **{GUESSED: every}),
        raw(ad_id=4, brand="BMW", model="X3", body="Жийп", **base, **{GUESSED: every}),
        raw(ad_id=5, brand="BMW", model="Бусад", body="Жийп", **base, **{GUESSED: every})])
    out = clean(df).set_index("ad_id")
    assert out.color.notna().tolist() == [True] + [False] * 4 and out.steering.isna().sum() == 4
    assert out.body[[1, 2, 3, 4]].tolist() == ["Суудлын тэрэг"] * 3 + ["Жийп"] and pd.isna(out.body[5])
    assert out.drive[2] == "Хойноо RWD" and pd.isna(out.drive[3])


def test_nonsense_mileage_becomes_nan():
    assert np.isnan(clean(raw(mileage=2.0)).mileage.iloc[0])


def test_impossible_engine_and_fuel_are_fixed():
    out = clean(pd.concat([
        raw(ad_id=1, engine=1.8), raw(ad_id=2, engine=5.0, fuel="Бензин"), raw(ad_id=3, brand="Lexus", model="LX 570", engine=5.7, fuel="Бензин"),
        raw(ad_id=4, brand="Lexus", model="LX 570", engine=0.4, fuel="Бензин"), raw(ad_id=5, brand="Nissan", model="Leaf", engine=0.0, fuel="Цахилгаан")],
        ignore_index=True)).set_index("ad_id")
    assert out.engine.tolist() == [1.8, 1.8, 5.7, 5.7, 0.0] and out.fuel[2] == "Хайбрид"
