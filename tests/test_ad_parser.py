from ad_parser import parse_ad, parse_text, parse_url


def test_parse_url_multiword_model(bundle):
    u = parse_url("https://www.unegui.mn/adv/99999999_toyota-land-cruiser-prado-150-2018-2023/",
                  bundle["options"]["brand_models"])
    assert u == {"ad_id": 99999999, "year": 2018, "import_year": 2023,
                 "brand": "Toyota", "model": "Land Cruiser Prado 150"}


def test_parse_url_hyphenated_brand(bundle):
    u = parse_url("https://www.unegui.mn/adv/1_mercedes-benz-e-class-2018-2026/", bundle["options"]["brand_models"])
    assert u["brand"] == "Mercedes-Benz" and u["model"] == "E-Class"


def test_parse_url_invalid(bundle):
    assert parse_url("https://example.com/car", bundle["options"]["brand_models"]) == {}


def test_parse_url_accuracy_on_dataset(bundle):
    L, bm = bundle["listings"], bundle["options"]["brand_models"]
    ok = sum(parse_url(r.url, bm).get("model") == r.model for r in L.itertuples())
    assert ok / len(L) > 0.95


def test_known_ad_uses_dataset_row(bundle):
    row = bundle["listings"].iloc[0]
    car, src = parse_ad(row.url, "", bundle)
    assert src == "өгөгдөлд байгаа зар"
    assert car["brand"] == row.brand and car["price"] == row.price


def test_parse_text(bundle):
    txt = """Үнэ: 45 сая ₮
Үйлдвэрлэсэн он: 2014
Орж ирсэн он: 2021
Явсан: 165 000 км
Мотор багтаамж: 1.8 л
Хөдөлгүүр
Хайбрид
Хүрд: Буруу
Өнгө: Сувдан цагаан
Хаалга: 5"""
    t = parse_text(txt, bundle["options"])
    assert t == {"price": 45e6, "year": 2014, "import_year": 2021, "mileage": 165_000, "engine": 1.8,
                 "fuel": "Хайбрид", "steering": "Буруу", "color": "Сувдан цагаан", "doors": 5}


def test_text_overrides_url(bundle):
    car, src = parse_ad("https://www.unegui.mn/adv/99999999_toyota-camry-2012-2024/", "Явсан: 90000 км", bundle)
    assert src == "холбоос + зарын текст"
    assert car["model"] == "Camry" and car["mileage"] == 90_000
