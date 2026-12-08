import numpy as np

from predict import explain, predict_many, predict_price, similar_listings


def test_prediction_is_sane(bundle, prius):
    r = predict_price(prius, bundle)
    assert 5e6 < r["price"] < 200e6
    assert r["low"] < r["price"] < r["high"]
    assert r["known_model"]


def test_unknown_model_flagged(bundle, prius):
    r = predict_price({**prius, "model": "Огт байхгүй загвар"}, bundle)
    assert not r["known_model"] and r["price"] > 0


def test_price_never_increases_with_mileage(bundle, prius):
    km = np.arange(0, 400_001, 20_000)
    p = predict_many([{**prius, "mileage": int(k)} for k in km], bundle).price.values
    assert np.all(np.diff(p) <= 1e-6 * p[:-1])


def test_price_never_increases_with_age(bundle, prius):
    years = np.arange(2005, 2021)  # import_year тогтмол, зөвхөн нас өөрчлөгдөнө
    p = predict_many([{**prius, "year": int(y), "import_year": 2020} for y in years], bundle).price.values
    assert np.all(np.diff(p) >= -1e-6 * p[:-1])


def test_shap_steps_add_up(bundle, prius):
    base, steps, final = explain(prius, bundle)
    assert np.isclose(final, predict_price(prius, bundle)["price"], rtol=1e-3)
    assert np.isclose(base + sum(s[1] for s in steps), final, rtol=1e-6)


def test_similar_listings_same_model(bundle, prius):
    sim = similar_listings(prius, bundle)
    assert len(sim) > 0 and (sim.model == "Prius 41").all()
