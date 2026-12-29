"""Next.js дэлгэцэнд үйлчлэх API. Тооцоолол бүгд src/predict.py-д байна.

Ажиллуулах:  uvicorn server:app --app-dir api --port 8000
"""
import sys
from pathlib import Path

import numpy as np
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from starlette.routing import Route

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from ad_parser import parse_ad  # noqa: E402
from predict import (compare_cars, explain, load_bundle, predict_many, predict_price, reliability,  # noqa: E402
                     similar_listings)

THIS_YEAR = 2026  # өгөгдөл цуглуулсан он; өгөгдөл шинэчлэхэд app/app.py-тай хамт солино
MAX_KM = 999_999
MAX_BODY = 50_000
MAX_CARS = 30
CHOICES = ("fuel", "drive", "body", "steering", "gearbox", "color", "interior", "condition", "leasing", "city", "district")
bundle = load_bundle()


def missing(v):
    return v is None or (isinstance(v, float) and np.isnan(v))


def number(raw, name, lo, hi):
    v = raw.get(name)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(v):
        return None
    return max(lo, min(hi, v))


def clean_car(raw):
    """Хөтчөөс ирсэн машиныг шалгана: танихгүй загвар бол 422, буруу утгыг хаяна."""
    opt = bundle["options"]
    if not isinstance(raw, dict) or raw.get("model") not in opt["brand_models"].get(str(raw.get("brand")), []):
        raise HTTPException(422, "unknown car")
    year, km = number(raw, "year", 1990, THIS_YEAR), number(raw, "mileage", 0, MAX_KM)
    if year is None or km is None:
        raise HTTPException(422, "year and mileage are required")
    imported = number(raw, "import_year", year, THIS_YEAR)
    car = {"brand": raw["brand"], "model": raw["model"], "year": int(year), "mileage": int(km),
           "import_year": THIS_YEAR if imported is None else int(imported)}
    for f, lo, hi in (("engine", 0, 8), ("doors", 2, 6)):
        car[f] = number(raw, f, lo, hi)
    for f in CHOICES:
        car[f] = raw.get(f) if raw.get(f) in [*opt[f], *(["Хөдөө орон нутаг"] if f == "district" else [])] else None
    return {k: v for k, v in car.items() if v is not None}


def ad(x):
    """Нэг зарын мөр → карт зурахад хэрэгтэй талбарууд."""
    return {"brand": x.brand, "model": x.model, "year": int(x.year), "mileage": None if missing(x.mileage) else int(x.mileage),
            "price": int(x.price), "pred": round(x.pred), "low": round(x.low), "high": round(x.high), "url": x.url}


def price(body):
    car = clean_car(body.get("car"))
    r = predict_price(car, bundle)
    base, parts, _ = explain(car, bundle, top=5)
    rel = reliability(car["brand"], car["model"], bundle)
    xs = sorted({*range(0, max(300_000, car["mileage"]) + 1, 20_000), car["mileage"]})
    curve = predict_many([{**car, "mileage": k} for k in xs], bundle).price
    return {"price": r["price"], "low": r["low"], "high": r["high"], "base": base,
            "parts": [[n, v] for n, v, _ in parts],
            "reliability": {k: rel[k] for k in ("n", "level", "median_ape")},
            "similar": [ad(x) for x in similar_listings(car, bundle, n=8).itertuples()],
            "curve": [[k, float(p)] for k, p in zip(xs, curve)]}


def prices(body):
    """Хадгалсан машинуудын үнийг нэг хүсэлтээр."""
    cars = body.get("cars")
    if not isinstance(cars, list) or not 0 < len(cars) <= MAX_CARS:
        raise HTTPException(422, f"1-{MAX_CARS} cars are required")
    return {"prices": predict_many([clean_car(c) for c in cars], bundle).astype(float).to_dict("records")}


def compare(body):
    """parts: хямдаас үнэтэй машин руу шилжихэд үнийг юу хэдээр өөрчилснийг харуулна."""
    a, b = clean_car(body.get("a")), clean_car(body.get("b"))
    P = predict_many([a, b], bundle)
    lo, hi = (a, b) if P.price[1] >= P.price[0] else (b, a)
    return {"prices": P.astype(float).to_dict("records"), "parts": [[n, v] for n, v in compare_cars(lo, hi, bundle)[:6]]}


def parse(body):
    """unegui.mn зарын холбоос, хуулсан текст → машины мэдэгдэж байгаа талбарууд."""
    got, _ = parse_ad(str(body.get("url") or "").strip(), str(body.get("text") or ""), bundle)
    if got.get("model") not in bundle["options"]["brand_models"].get(got.get("brand"), []):
        raise HTTPException(422, "car not recognised")
    keep = ("brand", "model", "year", "import_year", "mileage", "engine", "doors", *CHOICES)
    return {"car": {k: got[k] for k in keep if not missing(got.get(k))}, "ask": got.get("price")}


def endpoint(fn):
    async def handle(request):
        raw = await request.body()
        if len(raw) > MAX_BODY:
            raise HTTPException(413, "too large")
        try:
            body = await request.json()
        except ValueError:
            raise HTTPException(400, "invalid JSON")
        if not isinstance(body, dict):
            raise HTTPException(400, "invalid JSON")
        return JSONResponse(await run_in_threadpool(fn, body))
    return handle


async def health(_):
    return JSONResponse({"ok": True})


async def failed(_, exc):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


app = Starlette(routes=[Route("/api/health", health),
                        *(Route(f"/api/{fn.__name__}", endpoint(fn), methods=["POST"]) for fn in (price, prices, compare, parse))],
                exception_handlers={HTTPException: failed})
