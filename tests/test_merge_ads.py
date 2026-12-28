import pandas as pd

from merge_ads import merge, number, posted
from preprocess import add_features, clean, load_raw

OLD = "data/unegui_cars.xlsx"


def ad(**kw):
    return {"id": 1, "url": "https://www.unegui.mn/adv/1_x/", "brand": "Baic", "model": "bj40", "price": 50_000_000,
            "currency": "MNT", "Мотор багтаамж": "2.0 л", "Хурдны хайрцаг": "Автомат", "Хүрд": "Зөв", "Төрөл": "Жийп",
            "Өнгө": "Хар", "Үйлдвэрлэсэн он": 2022, "Орж ирсэн он": 2024, "Хөдөлгүүр": "Бензин", "Дотор өнгө": "Хар",
            "Лизинг": "Лизинггүй", "Хөтлөгч": "Бүх дугуй (4WD)", "Явсан": "20606 км", "Нөхцөл": "Дугаар авсан",
            "Хаалга": 5, "location": "Улаанбаатар — Хан-Уул — Яармаг", "date": "3 өдрийн өмнө", "collected": "2026-12-28", **kw}


def test_parsing():
    assert number("124,000 км") == 124000 and number("1.8 л") == 1.8
    assert posted("3 өдрийн өмнө", "2026-12-28") == pd.Timestamp("2026-12-25")
    assert posted("2 долоо хоногийн өмнө", "2026-12-28") == pd.Timestamp("2026-12-14")
    assert posted("2 цагийн өмнө", "2026-12-28") == pd.Timestamp("2026-12-28")


def test_merge_normalises_and_removes_duplicates():
    old = pd.read_excel(OLD)
    known = int(old["Зарын ID"].iloc[5])
    raw = pd.DataFrame([ad(), ad(id=2), ad(id=3, price=1), ad(id=4, price=None), ad(id=5, brand="Ачааны машин", model="Kia"),
                        ad(id=6, **{"Үйлдвэрлэсэн он": 2026, "Орж ирсэн он": 2011}), ad(id=known, price=77_000_000)])
    out, log = merge(old, raw)
    row = out[out["Зарын ID"] == 1].iloc[0]
    assert (row["Марк"], row["Загвар"], row["Хөтлөгч"], row["Дүүрэг"]) == ("BAIC", "BJ40", "Бүх дугуй 4WD", "Хан-Уул")
    assert not out["Зарын ID"].isin([2, 3, 4, 5, 6]).any() and out["Зарын ID"].is_unique
    assert out.loc[out["Зарын ID"] == known, "Үнэ (₮)"].item() == 77_000_000
    assert log["үнэ хэвийн бус"] == 1 and log["гол талбар дутуу"] == 1 and log["хуучин мөр шинэчлэгдсэн"] == 1
    assert list(out.columns) == list(old.columns)


def test_merged_file_passes_the_pipeline(tmp_path):
    out, _ = merge(pd.read_excel(OLD), pd.DataFrame([ad()]))
    out.to_excel(tmp_path / "m.xlsx", index=False)
    assert len(add_features(clean(load_raw(tmp_path / "m.xlsx")))) > 1300
