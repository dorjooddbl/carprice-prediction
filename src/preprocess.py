"""
Өгөгдөл цэвэрлэх, шинж чанар (feature) үүсгэх функцүүд.
Notebook, сургалтын скрипт, Streamlit апп гурвуулаа энэ модулийг ашиглана.
"""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder

REF_YEAR = 2026  # Өгөгдөл цуглуулсан он

# Эх баганын нэр -> богино англи нэр
RENAME = {
    "Зарын ID": "ad_id",
    "Марк": "brand",
    "Загвар": "model",
    "Үнэ (₮)": "price",
    "Үйлдвэрлэсэн он": "year",
    "Орж ирсэн он": "import_year",
    "Гүйлт (км)": "mileage",
    "Мотор багтаамж (л)": "engine",
    "Түлш": "fuel",
    "Хурдны хайрцаг": "gearbox",
    "Хүрдний байрлал": "steering",
    "Хөтлөгч": "drive",
    "Төрөл": "body",
    "Хаалга": "doors",
    "Гадна өнгө": "color",
    "Дотор өнгө": "interior",
    "Нөхцөл": "condition",
    "Лизинг": "leasing",
    "Хот / аймаг": "city",
    "Дүүрэг": "district",
    "Зарын холбоос": "url",
}

# km_per_year-г загварт ашиглахгүй: гүйлт ба насны monotonic хязгаарлалттай зөрчилддөг
NUM_FEATURES = ["age", "years_in_mn", "log_mileage", "engine", "doors"]
LOW_CAT_FEATURES = [
    "brand_grp", "fuel", "gearbox", "steering", "drive", "body",
    "color_grp", "interior", "condition", "leasing", "location",
]
HIGH_CAT_FEATURES = ["car_model"]
FEATURES = NUM_FEATURES + LOW_CAT_FEATURES + HIGH_CAT_FEATURES

# Үнэ заавал буурах ёстой шинж чанарууд (monotonic constraint)
MONOTONE = {"age": -1, "log_mileage": -1}

LABELS = {
    "car_model": "Марк+Загвар", "age": "Нас", "engine": "Мотор багтаамж", "log_mileage": "Гүйлт",
    "years_in_mn": "Монголд байгаа жил", "brand_grp": "Марк", "body": "Төрөл", "drive": "Хөтлөгч",
    "fuel": "Түлш", "condition": "Нөхцөл", "steering": "Хүрд", "leasing": "Лизинг", "location": "Байршил",
    "color_grp": "Гадна өнгө", "interior": "Дотор өнгө", "gearbox": "Хурдны хайрцаг", "doors": "Хаалга",
}


def load_raw(path):
    df = pd.read_excel(path)
    return df.rename(columns=RENAME)


GUESSED = "Таамгаар нөхсөн талбарууд"  # зарт бичээгүй тул цуглуулах үед таамгаар бөглөсөн баганын нэрс
# Бодит зараас кузов нь мэдэгдээгүй, таамаг нь илт буруу байсан загварууд
KNOWN_BODY = {
    **dict.fromkeys(["Audi A4", "BMW 6-сери", "Porsche Panamera", "Subaru Liberty", "Toyota Avensis", "Toyota Mark",
                     "Toyota Prius 35", "Toyota Runx", "Toyota Windom"], "Суудлын тэрэг"),
    **dict.fromkeys(["Mercedes-Benz B-Class", "Nissan Vanette", "Toyota Townace", "Toyota bB"], "Гэр бүлийн"),
}


def drop_guesses(df):
    """Таамгаар нөхсөн утгыг бодит мэт сургахгүй: өнгө, хүрд, хаалгыг хоосолно. Кузов, хөтлөгч нь загвараас
    хамаардаг тул ижил загварын БОДИТ заруудын түгээмэл утгаар солино, байхгүй бол хоосон үлдээнэ."""
    if GUESSED not in df:
        return df, 0
    df = df.reset_index(drop=True)
    notes = df[GUESSED].fillna("")
    car = df["brand"].astype(str) + " " + df["model"].astype(str)
    for label in ["Хүрдний байрлал", "Гадна өнгө", "Дотор өнгө", "Хаалга", "Хөтлөгч", "Төрөл"]:
        c, m = RENAME[label], notes.str.contains(label, regex=False)
        old = df[c].copy()
        df[c] = df[c].mask(m)
        if c in ("drive", "body"):
            real = df[df["model"] != "Бусад"].groupby(car)[c].agg(lambda v: v.mode().iloc[0] if v.notna().any() else None)
            fill = car.map(real)
            if c == "body":  # үлдсэн нь жийп гэсэн зөв таамгууд, харин «Бусад» загвар тодорхойгүй хэвээр
                fill = fill.fillna(car.map(KNOWN_BODY)).fillna(old.where(df["model"] != "Бусад"))
            df.loc[m, c] = fill[m]
    return df.drop(columns=GUESSED), int((notes != "").sum())


def fix_engine(df):
    """Зарын эзний бичилтийн алдаа: 0.4 л Land Cruiser, 5.0 л эсвэл бензин Prius гэх мэт. Мэдэгдэхгүй болсон хэмжээг
    ижил загварын голч утгаар нөхнө."""
    df = df.copy()
    prius = (df["brand"] == "Toyota") & df["model"].astype(str).str.startswith("Prius")
    hybrid = prius | ((df["brand"] + " " + df["model"].astype(str)).isin(["Toyota Sai", "Lexus HS"]))
    wrong_fuel = hybrid & (df["fuel"] != "Хайбрид")
    df.loc[wrong_fuel, "fuel"] = "Хайбрид"
    bad = ((df["fuel"] != "Цахилгаан") & (df["engine"] < 0.6)) | (prius & ~df["engine"].between(1.4, 2.0))
    bad &= df["engine"].notna()
    df["engine"] = df["engine"].mask(bad)
    known = df["engine"].where((df["fuel"] != "Цахилгаан") & (df["model"] != "Бусад"))
    typical = known.groupby([df["brand"], df["model"]]).transform("median")
    df["engine"] = df["engine"].fillna(typical.where(df["fuel"] != "Цахилгаан"))
    return df, int(wrong_fuel.sum()), int(bad.sum())


def clean(df):
    """Түүхий өгөгдлийг цэвэрлэх. Тайлбар бүрийг тайланд дурдсан."""
    df = df.copy()
    n0 = len(df)
    log = {}

    # 1. Давхардсан зар
    df = df.drop_duplicates(subset="ad_id")
    log["duplicates_removed"] = n0 - len(df)

    # 2. Марк тодорхойгүй ("Автомашин Бусад") мөрүүд — модель сургахад хэрэггүй
    mask = df["brand"].isna()
    # "Luxgen U7" гэх мэт загварын нэрнээс маркийг сэргээх
    df.loc[mask & df["model"].str.startswith("Luxgen"), "brand"] = "Luxgen"
    mask = df["brand"].isna()
    log["unknown_brand_removed"] = int(mask.sum())
    df = df[~mask]

    # Таамгаар нөхсөн утгууд
    df, log["rows_with_guesses"] = drop_guesses(df)

    # 3. Гүйлт: хэт өндөр (>1,000,000 км) утгыг алдаатай гэж үзэж хоосон болгох
    bad = df["mileage"] > 1_000_000
    log["mileage_too_high_to_nan"] = int(bad.sum())
    df.loc[bad, "mileage"] = np.nan
    # Гүйлтийг мянгаар бичсэн (жишээ: 97 = 97,000 км) — 3+ настай машинд < 1000 км
    age = REF_YEAR - df["year"]
    thousands = (df["mileage"] < 1000) & (df["mileage"] > 0) & (age >= 3)
    log["mileage_x1000_fixed"] = int(thousands.sum())
    df.loc[thousands, "mileage"] = df.loc[thousands, "mileage"] * 1000
    # 3+ настай мөртлөө 0 км, эсвэл 1, 2 гэх мэт санамсаргүй тоо — үнэмшилгүй
    zero_old = (df["mileage"] < 10_000) & (thousands | (df["mileage"] == 0)) & (age >= 3)
    log["mileage_zero_old_to_nan"] = int(zero_old.sum())
    df.loc[zero_old, "mileage"] = np.nan

    # 4. Мотор багтаамж: алдаатай бичилтийг засаж, цахилгаан машинд 0 гэж үзнэ
    df, log["hybrid_fuel_fixed"], log["engine_fixed"] = fix_engine(df)
    ev = (df["fuel"] == "Цахилгаан") & df["engine"].isna()
    df.loc[ev, "engine"] = 0.0

    # 5. Он логик шалгалт
    bad_year = df["import_year"] < df["year"]
    df.loc[bad_year, "import_year"] = df.loc[bad_year, "year"]

    # 6. Хоосон категори утгыг тусдаа ангилал болгох
    for c in ["condition", "leasing"]:
        df[c] = df[c].fillna("Тодорхойгүй")
    df["district"] = df["district"].fillna("Хөдөө орон нутаг")

    log["rows_final"] = len(df)
    df.attrs["clean_log"] = log
    return df.reset_index(drop=True)


def add_features(df, brand_counts=None, model_counts=None, min_brand=5, min_model=3):
    """Шинж чанар үүсгэх. brand_counts / model_counts нь сургалтын өгөгдлөөс
    тооцоолсон давтамж (апп дээр ашиглахад хадгална)."""
    df = df.copy()
    df["age"] = (REF_YEAR - df["year"]).clip(lower=0)
    df["years_in_mn"] = (REF_YEAR - df["import_year"]).clip(lower=0)
    df["log_mileage"] = np.log1p(df["mileage"])
    df["km_per_year"] = df["mileage"] / (df["age"] + 1)
    df["doors"] = df["doors"].astype(float)

    if brand_counts is None:
        brand_counts = df["brand"].value_counts().to_dict()
    df["brand_grp"] = df["brand"].where(df["brand"].map(brand_counts).fillna(0) >= min_brand, "Бусад")

    df["car_model"] = df["brand"].astype(str) + " " + df["model"].astype(str)
    if model_counts is None:
        model_counts = df["car_model"].value_counts().to_dict()
    rare = df["car_model"].map(model_counts).fillna(0) < min_model
    df.loc[rare, "car_model"] = df.loc[rare, "brand_grp"] + " (бусад загвар)"

    main_colors = {"Цагаан", "Хар", "Саарал", "Сувдан цагаан", "Хар саарал", "Мөнгөлөг"}
    df["color_grp"] = df["color"].where(df["color"].isin(main_colors), "Бусад өнгө")
    df["location"] = np.where(df["city"] == "Улаанбаатар", df["district"].fillna("УБ"), "Орон нутаг")
    df.attrs["brand_counts"] = brand_counts
    df.attrs["model_counts"] = model_counts
    return df


def make_preprocessor(scale=True):
    num = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler() if scale else "passthrough"),
    ])
    low = Pipeline([
        ("impute", SimpleImputer(strategy="constant", fill_value="Тодорхойгүй")),
        ("ohe", OneHotEncoder(handle_unknown="ignore", min_frequency=3, sparse_output=False)),
    ])
    high = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("te", TargetEncoder(target_type="continuous", random_state=42)),
    ])
    return ColumnTransformer([
        ("num", num, NUM_FEATURES),
        ("low", low, LOW_CAT_FEATURES),
        ("high", high, HIGH_CAT_FEATURES),
    ]).set_output(transform="pandas")


def make_cat_preprocessor():
    """CatBoost-д: ангиллын хувьсагчдыг кодлохгүй, текстээр нь үлдээнэ
    (CatBoost өөрөө ordered target statistics ашиглан кодолно)."""
    num = SimpleImputer(strategy="median")
    cat = SimpleImputer(strategy="most_frequent")
    return ColumnTransformer([
        ("num", num, NUM_FEATURES),
        ("cat", cat, LOW_CAT_FEATURES + HIGH_CAT_FEATURES),
    ]).set_output(transform="pandas")


def original_feature(name):
    """Хувиргасан баганын нэрийг (жишээ: low__fuel_Бензин) эх шинж чанар руу (fuel) буулгах."""
    base = name.split("__", 1)[-1]
    for f in sorted(FEATURES, key=len, reverse=True):
        if base == f or base.startswith(f + "_"):
            return f
    return base

