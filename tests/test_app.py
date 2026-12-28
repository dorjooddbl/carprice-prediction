"""Апп бүхэлдээ алдаагүй зурагдаж, хэрэглэгчийн гол урсгалууд ажиллаж байгааг шалгана."""
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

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
    by_key(app.get("button_group"), "used_1").set_value(True).run()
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
        box = app.selectbox(key="any_car_mn")
        k = next(o for o in options if o[0] == brand and model in (None, o[1]))
        box.set_value(k).run()
        click(app, "Үнийг харах")
        assert brand in page(app)
        click(app, "Өөр машин үзэх")


def test_deals_empty_filter(app):
    app.multiselect(key="brands").set_value(["Volvo"]).run()
    app.slider(key="budget").set_value(10).run()
    assert not app.exception and app.info


def visible_text(at):
    """Хэрэглэгчид харагдах бүх текст (CSS, хэл солих товчийг эс тооцвол)."""
    out = [m.value for m in at.markdown if "<style>" not in m.value] + [h.value for h in [*at.header, *at.subheader]]
    for w in [*at.button, *at.slider, *at.selectbox, *at.multiselect, *at.number_input, *at.text_input, *at.text_area]:
        out.append(w.label)
        out += [str(o) for o in getattr(w, "options", [])]
        out.append(getattr(w, "placeholder", None) or "")
    out += [x.label for x in [*at.tabs, *at.expander]]
    return [o for o in out if o != "МН"]


def test_english_has_no_mongolian_left(app):
    app.button(key="lang_btn").click().run()
    cyrillic = lambda at: [o for o in visible_text(at) if any("\u0400" <= ch <= "\u04ff" for ch in o)]  # noqa: E731
    assert not app.exception and cyrillic(app) == []
    click(app, "Toyota Prius 41")
    assert cyrillic(app) == []
    by_key(app.number_input, "ask_").set_value(20.0).run()
    click(app, "Show the price")
    assert cyrillic(app) == []


def test_language_and_theme_switch_keep_the_car(app):
    click(app, "Toyota Harrier")
    by_key(app.slider, "km_1").set_value(80).run()
    by_key(app.get("button_group"), "used_1").set_value(True).run()
    by_key(app.number_input, "ask_").set_value(55.0).run()
    click(app, "Үнийг харах")
    before = dict(app.session_state.car)
    for key in ("lang_btn", "theme_btn", "lang_btn", "theme_btn"):
        app.button(key=key).click().run()
        assert not app.exception
        assert app.session_state.car == before and app.session_state.ask == 55e6


def test_dark_is_default_and_light_link_opens_light(app):
    assert app.session_state.theme == "dark"
    light = AppTest.from_file(APP, default_timeout=60)
    light.query_params["theme"] = "light"
    light.run()
    assert not light.exception and light.session_state.theme == "light"


def test_mileage_box_and_slider_follow_each_other(app):
    click(app, "Toyota Prius 41")
    by_key(app.number_input, "kmbox_").set_value(137_250).run()
    assert app.session_state.car["mileage"] == 137_250 and by_key(app.slider, "km_1").value == 135
    by_key(app.slider, "km_1").set_value(90).run()
    assert app.session_state.car["mileage"] == 90_000 and by_key(app.number_input, "kmbox_").value == 90_000
    by_key(app.number_input, "kmbox_").set_value(137).run()
    assert "137000 гэж оруулаарай" in page(app)
    by_key(app.number_input, "kmbox_").set_value(700_000).run()
    click(app, "Үнийг харах")
    assert "700,000 км" in page(app)


def open_link(link):
    at = AppTest.from_file(APP, default_timeout=60)
    for k, v in parse_qsl(urlsplit(link).query):
        at.query_params[k] = v
    return at.run()


def test_shared_link_opens_the_same_result(app, monkeypatch):
    import ui
    links = []
    monkeypatch.setattr(ui, "share", lambda url, text: links.append(url))
    click(app, "Toyota Harrier")
    by_key(app.number_input, "kmbox_").set_value(83_400).run()
    by_key(app.get("button_group"), "used_1").set_value(True).run()
    by_key(app.number_input, "ask_").set_value(41.5).run()
    click(app, "Үнийг харах")
    by_key(app.selectbox, "color_").set_value("Улаан").run()
    by_key(app.number_input, "engine_").set_value(3.0).run()
    other = open_link(links[-1])
    assert not other.exception and other.session_state.step == 2
    assert other.session_state.car == app.session_state.car and other.session_state.ask == 41.5e6
    click(other, "Өөр машин үзэх")  # холбоос дахин нээгдэж эхлэлийг булаахгүй
    assert other.session_state.step == 0


@pytest.mark.parametrize("query", ["brand=Toyota", "brand=X&model=Y", "brand=Toyota&model=Prius 41&year=abc&km=-5&ask=nan&fuel=zzz&engine=inf"])
def test_broken_shared_link_is_harmless(query):
    at = open_link("http://x/?" + query)
    assert not at.exception
