"""
Цуглуулсан зарын CSV файлуудыг unegui_cars.xlsx-ийн бүтэц рүү хөрвүүлж нэгтгэнэ.

    python src/merge_ads.py part_1.csv part_2.csv --out data/unegui_cars_new.xlsx

Эх өгөгдлийг дарж бичихгүй: шинэ файл үүсгээд, загвар сайжирсныг шалгасны дараа солино.
"""
import argparse
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
COLUMNS = {  # зарын хуудасны шошго -> манай багана
    "id": "Зарын ID", "brand": "Марк", "model": "Загвар", "price": "Үнэ (₮)", "Үйлдвэрлэсэн он": "Үйлдвэрлэсэн он",
    "Орж ирсэн он": "Орж ирсэн он", "Явсан": "Гүйлт (км)", "Мотор багтаамж": "Мотор багтаамж (л)", "Хөдөлгүүр": "Түлш",
    "Хурдны хайрцаг": "Хурдны хайрцаг", "Хүрд": "Хүрдний байрлал", "Хөтлөгч": "Хөтлөгч", "Төрөл": "Төрөл",
    "Хаалга": "Хаалга", "Өнгө": "Гадна өнгө", "Дотор өнгө": "Дотор өнгө", "Нөхцөл": "Нөхцөл", "Лизинг": "Лизинг",
    "url": "Зарын холбоос",
}
NEEDED = ["Зарын ID", "Марк", "Загвар", "Үнэ (₮)", "Үйлдвэрлэсэн он", "Орж ирсэн он"]
NOT_CARS = {"Ачааны машин"}  # машины хуудсанд санал болгосон зараар орж ирдэг
PRICE_RANGE = (1_000_000, 3_000_000_000)  # үүнээс гадуурх нь бичилтийн алдаа эсвэл "тохиролцоно" гэсэн зар
# Дахин нийтэлсэн зарыг таних талбарууд
SAME_CAR = ["Марк", "Загвар", "Үйлдвэрлэсэн он", "Орж ирсэн он", "Гүйлт (км)", "Мотор багтаамж (л)", "Гадна өнгө", "Дүүрэг", "Үнэ (₮)"]


def number(s):
    """'124000 км' → 124000, '1.8 л' → 1.8"""
    m = re.search(r"\d+(?:\.\d+)?", str(s).replace(" ", "").replace(",", ""))
    return float(m.group()) if m else None


def posted(text, collected):
    """'3 өдрийн өмнө' гэх мэтийг огноо болгоно."""
    day, s = pd.Timestamp(collected), str(text).lower()
    n = int(number(s) or 1)
    for word, days in (("өчигдөр", 1), ("өдрийн", n), ("долоо хоног", 7 * n), ("сарын", 30 * n), ("жилийн", 365 * n)):
        if word in s:
            return day - pd.Timedelta(days=days)
    return day if re.search("өнөөдөр|цагийн|минут|секунд", s) else pd.NaT


def same_spelling(values, known):
    """Том, жижиг үсэг, зайн зөрүүтэй нэрийг өмнөх өгөгдлийн бичлэгт тааруулна."""
    key = lambda v: re.sub(r"\s+", " ", str(v)).strip().lower()  # noqa: E731
    names = {}
    for v in [*known, *values]:
        if pd.notna(v):
            names.setdefault(key(v), re.sub(r"\s+", " ", str(v)).strip())
    return values.map(lambda v: names[key(v)] if pd.notna(v) else v)


def convert(raw, old):
    raw = raw[raw["currency"].fillna("MNT") == "MNT"]
    df = raw[list(COLUMNS)].rename(columns=COLUMNS)
    for c in ("Гүйлт (км)", "Мотор багтаамж (л)", "Хаалга", "Үнэ (₮)", "Үйлдвэрлэсэн он", "Орж ирсэн он"):
        df[c] = pd.to_numeric(df[c].map(number, na_action="ignore"))
    df["Хөтлөгч"] = df["Хөтлөгч"].str.replace(r"[()]", "", regex=True)
    for c in ("Марк", "Загвар"):
        df[c] = same_spelling(df[c], old[c])
    place = raw["location"].fillna("").str.split(" — ", expand=True).reindex(columns=range(3))
    df["Хот / аймаг"], df["Байршил"] = place[0].replace("", None), place[2]
    df["Дүүрэг"] = place[1].where(place[0] == "Улаанбаатар")
    df["Нийтэлсэн огноо (тооцоолсон)"] = [posted(a, b) for a, b in zip(raw["date"], raw["collected"])]
    return df


def merge(old, raw):
    """Буцаах: (нэгтгэсэн өгөгдөл, тоон тайлан). Ижил ID-тай зарын шинэ хувилбарыг үлдээнэ."""
    new, log = convert(raw, old), {"уншсан": len(raw)}
    new = new.drop_duplicates("Зарын ID", keep="last")
    cars = new[~new["Марк"].isin(NOT_CARS)]
    log["ачааны машин"] = len(new) - len(cars)
    new = cars
    full = new[new[NEEDED].notna().all(axis=1)]
    log["гол талбар дутуу"] = len(new) - len(full)
    ok = full[full["Үнэ (₮)"].between(*PRICE_RANGE)]
    log["үнэ хэвийн бус"] = len(full) - len(ok)
    logical = ok[ok["Орж ирсэн он"] >= ok["Үйлдвэрлэсэн он"]]
    log["он зөрчилтэй"] = len(ok) - len(logical)
    ok = logical
    log["хуучин мөр шинэчлэгдсэн"] = int(old["Зарын ID"].isin(ok["Зарын ID"]).sum())
    both = pd.concat([ok, old[~old["Зарын ID"].isin(ok["Зарын ID"])]], ignore_index=True)
    out = both.drop_duplicates(SAME_CAR)
    log["дахин нийтэлсэн зар"] = len(both) - len(out)
    log["нийт"] = len(out)
    out = out.reindex(columns=[*old.columns])
    ints = ["Зарын ID", "Үнэ (₮)", "Үйлдвэрлэсэн он", "Орж ирсэн он"]
    return out.astype({c: "int64" for c in ints}).reset_index(drop=True), log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--old", type=Path, default=ROOT / "data" / "unegui_cars.xlsx")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "unegui_cars_new.xlsx")
    a = ap.parse_args()
    if a.out.resolve() == a.old.resolve():
        ap.error("--out нь эх файлаас өөр байх ёстой")
    out, log = merge(pd.read_excel(a.old), pd.concat([pd.read_csv(f) for f in a.files], ignore_index=True))
    out.to_excel(a.out, index=False)
    print("\n".join(f"{k}: {v}" for k, v in log.items()))


if __name__ == "__main__":
    main()
