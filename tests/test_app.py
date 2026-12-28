"""Апп бүхэлдээ алдаагүй зурагдаж, хэрэглэгчийн гол урсгалууд ажиллаж байгааг шалгана."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app" / "app.py")


@pytest.fixture
def app():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    return at


def page(at):
    return " ".join(m.value for m in at.markdown)


def by_key(widgets, prefix):
    return next(w for w in widgets if w.key and w.key.startswith(prefix))


def click(at, text):
    next(b for b in at.button if b.label == text).click().run()
    assert not at.exception


def test_three_steps_to_price_and_verdict(app):
    click(app, "Toyota Prius 41")
    assert "2-р алхам" in page(app)
    by_key(app.slider, "year_1").set_value(2015).run()
    click(app, "Үнийг харах")
    assert "Toyota Prius 41, 2015 он" in page(app) and 'class="verdict' not in page(app)
    by_key(app.number_input, "ask_").set_value(500.0).run()
    assert "Үнэтэй байна" in page(app)
    by_key(app.number_input, "ask_").set_value(1.0).run()
    assert not app.exception and "Хямд байна" in page(app)


def test_values_survive_going_back(app):
    click(app, "Toyota Harrier")
    by_key(app.slider, "km_1").set_value(200).run()
    click(app, "Үнийг харах")
    assert "200,000 км" in page(app)
    by_key(app.slider, "km_1").set_value(90).run()
    by_key(app.slider, "km_1").set_value(95).run()  # дараалсан хоёр өөрчлөлт хоёулаа үйлчилнэ
    assert "95,000 км" in page(app)
    click(app, "Өөр машин үзэх")
    click(app, "Toyota Prius 30")
    click(app, "Үнийг харах")
    assert "Toyota Prius 30" in page(app)


def test_used_in_mongolia_import_year_never_before_production(app):
    click(app, "Toyota Prius 41")
    by_key(app.slider, "year_1").set_value(2014).run()
    by_key(app.get("button_group"), "used_1").set_value("Тийм").run()
    by_key(app.slider, "imp_1").set_value(2015).run()
    by_key(app.slider, "year_1").set_value(2018).run()
    assert not app.exception
    assert app.session_state.car["import_year"] >= 2018


def test_import_from_link(app):
    app.text_input[0].set_value("https://www.unegui.mn/adv/1_toyota-land-cruiser-prado-150-2018-2023/")
    click(app, "Зарыг шалгах")
    car = app.session_state.car
    assert (car["model"], car["year"], car["import_year"]) == ("Land Cruiser Prado 150", 2018, 2023)
    click(app, "Үнийг харах")


def test_bad_link_shows_help(app):
    app.text_input[0].set_value("https://example.com/")
    click(app, "Зарыг шалгах")
    assert app.error and app.session_state.step == 0


def test_unusual_models_can_be_priced(app, bundle):
    options = [(b, m) for b, ms in bundle["options"]["brand_models"].items() for m in ms]
    for brand, model in [("Volvo", None), ("BYD", "Dolphin"), ("Toyota", "Бусад")]:
        box = app.selectbox(key="any_car")
        k = next(o for o in options if o[0] == brand and model in (None, o[1]))
        box.set_value(k).run()
        click(app, "Үнийг харах")
        assert brand in page(app)
        click(app, "Өөр машин үзэх")


def test_deals_empty_filter(app):
    app.multiselect(key="brands").set_value(["Volvo"]).run()
    app.slider(key="budget").set_value(10).run()
    assert not app.exception and app.info
