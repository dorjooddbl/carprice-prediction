"""Next.js дэлгэцийн API: хариу нь загвартай таарч, буруу өгөгдөлд унахгүй байх ёстой."""
import json
import sys
from pathlib import Path

import pytest
from starlette.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
import export  # noqa: E402
from predict import predict_price  # noqa: E402
from server import app  # noqa: E402

api = TestClient(app)


def test_price_matches_model(prius, bundle):
    r = api.post("/api/price", json={"car": prius}).json()
    want = predict_price(prius, bundle)
    assert r["price"] == pytest.approx(want["price"]) and r["low"] < r["price"] < r["high"]
    assert r["base"] + sum(v for _, v in r["parts"]) == pytest.approx(r["price"], rel=1e-3)
    assert r["similar"] and [150_000, pytest.approx(want["price"])] in r["curve"]
    assert all(a[1] >= b[1] for a, b in zip(r["curve"], r["curve"][1:]))


def test_every_car_can_be_priced():
    for c in json.loads(export.OUT.read_text(encoding="utf-8"))["cars"][::12]:
        car = {**c["usual"], "brand": c["brand"], "model": c["model"], "year": c["year"], "mileage": c["mileage"]}
        assert api.post("/api/price", json={"car": car}).status_code == 200, c


def test_compare_adds_up_whatever_the_order(prius):
    newer = {**prius, "year": 2018}
    r = api.post("/api/compare", json={"a": prius, "b": newer}).json()
    s = api.post("/api/compare", json={"a": newer, "b": prius}).json()
    assert r["prices"] == s["prices"][::-1] and r["prices"][1]["price"] > r["prices"][0]["price"]
    assert r["parts"] == s["parts"] and r["parts"][0][1] > 0


def test_parse_link():
    r = api.post("/api/parse", json={"url": "https://www.unegui.mn/adv/1_toyota-land-cruiser-prado-150-2018-2023/"}).json()
    assert (r["car"]["model"], r["car"]["year"], r["car"]["import_year"]) == ("Land Cruiser Prado 150", 2018, 2023)
    assert api.post("/api/parse", json={"url": "https://example.com/"}).status_code == 422


@pytest.mark.parametrize("car", [None, [], {}, {"brand": "X", "model": "Y"}, {"brand": ["Toyota"], "model": "Prius 41"},
                                 {"brand": "Toyota", "model": "Prius 41"}, {"brand": "Toyota", "model": "Prius 41", "year": "a", "mileage": 1}])
def test_bad_car_is_refused(car):
    assert api.post("/api/price", json={"car": car}).status_code == 422


def test_bad_values_are_ignored_and_bad_json_refused(prius):
    odd = {**prius, "fuel": "zzz", "color": ["x"], "engine": "big", "doors": 99, "mileage": -5, "import_year": 1900}
    assert api.post("/api/price", json={"car": odd}).status_code == 200
    assert api.post("/api/price", content=b"{").status_code == 400
    assert api.post("/api/price", content=b"[1]").status_code == 400


def test_exported_data_is_up_to_date():
    """Загвар, өгөгдөл шинэчлээд `python api/export.py` ажиллуулахаа мартвал энд баригдана."""
    meta = export.build()
    assert json.loads(export.OUT.read_text(encoding="utf-8")) == json.loads(json.dumps(meta))
    assert json.loads(export.PAGES.read_text(encoding="utf-8")) == json.loads(json.dumps(export.build_pages(meta["cars"])))


def test_car_pages_match_the_api():
    """Машины хуудасны үнэ нь тэр машиныг сайт дээр нээхэд гарах үнэтэй ижил, шинэ он хямд байхгүй."""
    pages = json.loads(export.PAGES.read_text(encoding="utf-8"))
    cars = {f"{c['brand']} {c['model']}": c for c in json.loads(export.OUT.read_text(encoding="utf-8"))["cars"]}
    for key in list(pages)[::25]:
        c = cars[key]
        year = next(y for y in pages[key]["years"] if y[0] == c["year"])
        car = {**c["usual"], "brand": c["brand"], "model": c["model"], "year": c["year"], "import_year": 2026, "mileage": c["mileage"]}
        r = api.post("/api/prices", json={"cars": [car]}).json()["prices"][0]
        assert year[1] == c["mileage"] and year[2:] == [round(r[k]) for k in ("price", "low", "high")], key
        assert len(pages[key]["ads"]) == c["n"]
    assert all(b[2] >= a[2] * 0.998 for p in pages.values() for a, b in zip(p["years"], p["years"][1:]))


def test_prices_for_saved_cars(prius):
    r = api.post("/api/prices", json={"cars": [prius, {**prius, "year": 2018}]}).json()["prices"]
    assert r[0]["price"] == pytest.approx(api.post("/api/price", json={"car": prius}).json()["price"]) and r[1]["price"] > r[0]["price"]
    for bad in ([], [prius] * 31, "x", [{"brand": "X", "model": "Y"}]):
        assert api.post("/api/prices", json={"cars": bad}).status_code == 422
