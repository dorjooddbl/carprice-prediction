"""
Авто машины үнэ таамаглах вэб апп.
Ажиллуулах:  streamlit run app/app.py

Хэрэглэгчийн урсгал («Үнэ мэдэх» таб): 1) машинаа сонгох → 2) он, гүйлт → 3) үнэ.
Сонгосон машин session_state.car-д хадгалагдана; алхам солигдоход widget-ийн утга устдаг тул
widget бүрийг түүнээс сэргээнэ (seed).
"""
import json
import sys
from pathlib import Path
from urllib.parse import urlencode

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "app")]
import ui  # noqa: E402
from ui import t, val  # noqa: E402
from ad_parser import parse_ad  # noqa: E402
from predict import (compare_cars, explain, load_bundle, predict_many, predict_price, reliability,  # noqa: E402
                     similar_listings)

st.set_page_config(page_title="Тах: машины үнэ мэдэх", page_icon=str(ROOT / "app" / "static" / "icon.png"), layout="wide",
                   initial_sidebar_state="collapsed")
S = st.session_state
# Хэл, горим холбоост хадгалагдана (?lang=en&theme=light): refresh хийх, хуваалцахад хэвээр үлдэнэ
S.setdefault("lang", "en" if st.query_params.get("lang") == "en" else "mn")
S.setdefault("theme", "light" if st.query_params.get("theme") == "light" else "dark")
ui.html(ui.css())
FIG_DIR = ROOT / "reports" / "figures"
THIS_YEAR = 2026  # өгөгдөл цуглуулсан он; загвар насыг үүнээс тооцдог тул өгөгдөл шинэчлэхэд хамт солино
MAX_KM = 999_999
OTHER = "Бусад"  # өгөгдөлд олон өөр загварыг нэгтгэсэн нэр


@st.cache_resource
def get_bundle():
    return load_bundle()


@st.cache_data
def get_metrics():
    return json.load(open(ROOT / "models" / "metrics.json", encoding="utf-8"))


bundle = get_bundle()
M = get_metrics()
opt = bundle["options"]
L = bundle["listings"]


# Бүх таб дахин зурагддаг тул загварын тооцооллыг кэшилнэ
@st.cache_data(max_entries=500)
def c_price(car):
    return predict_price(car, bundle)


@st.cache_data(max_entries=500)
def c_many(cars):
    return predict_many(cars, bundle)


@st.cache_data(max_entries=500)
def c_explain(car, top):
    return explain(car, bundle, top=top)


@st.cache_data(max_entries=500)
def c_compare(a, b):
    return compare_cars(a, b, bundle)


@st.cache_data
def c_rel(brand, model):
    return reliability(brand, model, bundle)


MODEL_N = L.groupby(["brand", "model"]).size().to_dict()
CARS = sorted(((b, m) for b, ms in opt["brand_models"].items() for m in ms),
              key=lambda k: (-MODEL_N.get(k, 0), k))
POPULAR = [k for k in CARS if k[1] != OTHER][:8]


# ================================================================ Туслах функцууд
def clip(v, lo, hi):
    return max(lo, min(hi, v))


def missing(v):
    return v is None or (isinstance(v, float) and np.isnan(v))


def label(k):
    return f"{k[0]} {t('(бусад загвар)', '(other model)')}" if OTHER in k[1] else f"{k[0]} {val(k[1])}"


NAMES = {k: label(k) for k in CARS}  # идэвхтэй хэл дээрх нэрс


def title(car):
    return f"{label((car['brand'], car['model']))}, {car['year']}{t(' он', '')}"


def new_car(brand, model, **known):
    """Загварын түгээмэл утгаар бөглөсөн машин; known нь зараас уншсан утгууд."""
    X = L[(L.brand == brand) & (L.model == model)]
    km = X.mileage.median()
    car = dict(bundle["defaults"].get(f"{brand} {model}", {}))
    car = {k: v for k, v in car.items() if not missing(v)}
    car.update(brand=brand, model=model, year=int(X.year.median()) if len(X) else 2015, import_year=THIS_YEAR,
               mileage=120_000 if missing(km) else int(round(km / 5000) * 5000))
    car.update({k: v for k, v in known.items() if k != "price" and not missing(v)})
    car["year"] = clip(int(car["year"]), 1990, THIS_YEAR)
    car["import_year"] = clip(int(car["import_year"]), car["year"], THIS_YEAR)
    car["mileage"] = clip(int(car["mileage"]), 0, MAX_KM)
    return car


def begin(car, ask=None, step=1):
    S.update(car=car, ask=ask, step=step, n=S.get("n", 0) + 1)


# Сонголтын жагсаалтын текст хэлээс хамаардаг тул тэдгээр widget-ийн key-д S.lang орно.
def go_to(step):
    S.step = step


def switch(name, value):
    S[name] = value
    st.query_params[name] = value


def seed(key, value):
    S.setdefault(key, value)
    return key


def mileage(car, key):
    """Гүйлтийг яг тоогоор бичих эсвэл гулсуулж сонгоно. Хоёр widget бие биеэ дагана."""
    box, bar = f"kmbox_{key}", f"km_{key}"
    on_bar = lambda km: min(int(round(km / 5000) * 5), 500)  # noqa: E731
    seed(box, car["mileage"])
    seed(bar, on_bar(car["mileage"]))

    def typed():
        if S[box] is None:  # талбарыг хоосолбол өмнөх утга хэвээр
            S[box] = car["mileage"]
        S[bar] = on_bar(S[box])

    def dragged():
        S[box] = S[bar] * 1000
    with st.container(key=f"mileage_{key}", gap="small"):
        km = st.number_input(t("Хэдэн км явсан бэ?", "How far has it been driven? (km)"), 0, MAX_KM, step=5000, key=box, on_change=typed)
        st.slider(t("Гүйлт, мянган км", "Mileage, thousand km"), 0, 500, step=5, format=t("%d мянган км", "%d thousand km"), key=bar,
                  on_change=dragged, label_visibility="collapsed")
    if 0 < km < 1000 and car["year"] <= THIS_YEAR - 3:
        ui.note(t(f"{km} мянган км гэж бичих гэсэн бол {km * 1000} гэж оруулаарай.",
                  f"If you meant {km} thousand km, enter {km * 1000}."))
    return km


def usage(car, key):
    """Он, гүйлт, Монголд унасан эсэх. Өөрчилсөн шинэ dict буцаана."""
    car = dict(car)
    ys = [*L[(L.brand == car["brand"]) & (L.model == car["model"])].year, car["year"]]
    lo, hi = max(int(min(ys)) - 3, 1990), min(int(max(ys)) + 3, THIS_YEAR)
    # Хүрээ нь машины эхний оноос хамаарах тул key тогтвортой байхын тулд нэг удаа тогтооно
    lo, hi = S.setdefault(f"span_{key}", (lo, hi))
    if lo < hi:
        car["year"] = st.slider(t("Хэдэн онд үйлдвэрлэсэн бэ?", "What year was it made?"), lo, hi, key=seed(f"year_{key}", clip(car["year"], lo, hi)))
    car["mileage"] = mileage(car, key)
    if car["year"] >= THIS_YEAR:  # энэ оны машин зөвхөн энэ онд орж ирсэн байж болно
        car["import_year"] = THIS_YEAR
        return car
    names = {False: t("Үгүй, шинэ орж ирсэн", "No, newly imported"), True: t("Тийм", "Yes")}
    used = st.segmented_control(t("Монголд унаж байсан уу?", "Has it been driven in Mongolia?"), [False, True], required=True,
                                format_func=names.get, key=seed(f"used_{key}", car["import_year"] < THIS_YEAR))
    if not used:
        car["import_year"] = THIS_YEAR
    elif car["year"] == THIS_YEAR - 1:
        car["import_year"] = car["year"]
    else:
        y = car["year"]
        start = car["import_year"] if car["import_year"] < THIS_YEAR else THIS_YEAR - 3
        k = seed(f"imp_{key}", start)
        S[k] = clip(S[k], y, THIS_YEAR - 1)
        car["import_year"] = st.slider(t("Хэдэн онд Монголд орж ирсэн бэ?", "What year was it imported?"), y, THIS_YEAR - 1, key=k)
    return car


def ask_price(key):
    """Зарын үнэ (₮) эсвэл None."""
    v = st.number_input(t("Хэдээр зарж байна вэ? (сая ₮)", "What is the asking price? (million ₮)"), 0.1, 3000.0, step=1.0, format="%.1f",
                        key=seed(f"ask_{key}", S.ask / 1e6 if S.get("ask") else None), 
                        placeholder=t("Мэдэхгүй бол хоосон орхиорой", "Leave empty if you don't know"),
                        help=t("Жишээ нь 32 сая төгрөг бол 32 гэж бичнэ. Оруулбал хямд, үнэтэйг нь хэлнэ.",
                               "For ₮32 million, type 32. We will tell you if it is cheap or expensive."))
    S.ask = v * 1e6 if v else None


# Загварын түгээмэл утга мэдэгдэхгүй үед хэрэглэх утга
SPEC_FALLBACK = {"fuel": "Бензин", "drive": "Урдаа FWD", "body": "Суудлын тэрэг", "steering": "Буруу", "gearbox": "Автомат",
                 "color": "Цагаан", "condition": "Тодорхойгүй", "leasing": "Тодорхойгүй", "city": "Улаанбаатар",
                 "district": "Хан-Уул"}
SHARED_FIELDS = [*SPEC_FALLBACK, "interior"]


def share_link(car, ask):
    """Энэ машин, үнийг нээх холбоос. Урт болгохгүйн тулд түгээмэл утгаас өөр үзүүлэлтийг л оруулна."""
    usual = new_car(car["brand"], car["model"])
    q = {"brand": car["brand"], "model": car["model"], "year": car["year"], "import": car["import_year"], "km": car["mileage"]}
    if ask:
        q["ask"] = f"{ask / 1e6:g}"
    for f in SHARED_FIELDS:
        v = car.get(f)
        if v and v != usual.get(f, SPEC_FALLBACK.get(f)) and not (f == "district" and v not in opt["district"]):
            q[f] = ui.VALUES_EN.get(v, v)
    for f in ("engine", "doors"):
        if not missing(car.get(f)) and car[f] != usual.get(f):
            q[f] = f"{car[f]:g}"
    q.update({k: v for k, v in (("lang", S.lang), ("theme", S.theme)) if v not in ("mn", "dark")})
    # Streamlit Cloud апп-ыг дотоод замд (/~/+/) ажиллуулдаг, хуваалцах хаягт хэрэггүй
    base = (st.context.url or "").split("?")[0].split("/~/")[0].rstrip("/")
    return f"{base}/?{urlencode(q)}"


def open_shared():
    """Хуваалцсан холбоосоор орж ирвэл шууд үр дүнг нээнэ. Буруу утгыг үл тоомсорлоно."""
    q = st.query_params.to_dict()
    if S.get("opened") or q.get("model") not in opt["brand_models"].get(q.get("brand"), []):
        return
    S.opened = True

    def num(name, lo, hi):
        try:
            v = float(q[name])
            return clip(v, lo, hi) if np.isfinite(v) else None
        except (KeyError, ValueError):
            return None
    known = {"year": num("year", 1990, THIS_YEAR), "import_year": num("import", 1990, THIS_YEAR), "mileage": num("km", 0, MAX_KM),
             "engine": num("engine", 0, 8), "doors": num("doors", 2, 6)}
    for f in SHARED_FIELDS:
        known[f] = next((v for v in opt[f] if f in q and q[f] in (v, ui.VALUES_EN.get(v))), None)
    ask = num("ask", 0.1, 3000)
    begin(new_car(q["brand"], q["model"], **known), ask=ask * 1e6 if ask else None, step=2)
    for k in set(q) - {"lang", "theme"}:  # машинаа өөрчилсний дараа хаяг хуучирч үлдэхгүй
        del st.query_params[k]


def specs(car, key):
    """Мотор, хөтлөгч зэрэг нарийн үзүүлэлт."""
    car = dict(car)

    def one(text, field, fallback):
        o = opt[field]
        cur = car.get(field) if car.get(field) in o else fallback if fallback in o else o[0]
        car[field] = st.selectbox(text, o, format_func={x: val(x) for x in o}.get, key=seed(f"{field}_{S.lang}_{key}", cur))
    if car.get("fuel") != "Цахилгаан":
        car["engine"] = st.number_input(t("Мотор (литр)", "Engine (litres)"), 0.0, 8.0, step=0.1, format="%.1f",
                                        key=seed(f"engine_{key}", clip(float(car.get("engine") or 2.0), 0.0, 8.0)))
    one(t("Түлш", "Fuel"), "fuel", SPEC_FALLBACK["fuel"])
    one(t("Хөтлөгч", "Drivetrain"), "drive", SPEC_FALLBACK["drive"])
    one(t("Төрөл", "Body type"), "body", SPEC_FALLBACK["body"])
    one(t("Хүрд", "Steering"), "steering", SPEC_FALLBACK["steering"])
    one(t("Хурдны хайрцаг", "Gearbox"), "gearbox", SPEC_FALLBACK["gearbox"])
    one(t("Гадна өнгө", "Colour"), "color", SPEC_FALLBACK["color"])
    one(t("Нөхцөл", "Condition"), "condition", SPEC_FALLBACK["condition"])
    one(t("Лизинг", "Leasing"), "leasing", SPEC_FALLBACK["leasing"])
    one(t("Хот, аймаг", "City or province"), "city", SPEC_FALLBACK["city"])
    if car["city"] == "Улаанбаатар":  # дүүрэг зөвхөн УБ-д утгатай
        car["district"] = car.get("district") if car.get("district") in opt["district"] else "Хан-Уул"
    else:
        car["district"] = "Хөдөө орон нутаг"
    return car


def feature(name, car):
    """Загварын шинж чанарын нэрийг энгийн үгээр → (нэр, энэ машины утга)."""
    here, age = THIS_YEAR - car["import_year"], THIS_YEAR - car["year"]
    years = lambda n: t(f"{n} жил", f"{n} year{'' if n == 1 else 's'}")  # noqa: E731
    return {
        "Нас": (t("Машины нас", "Age"), years(age) if age else t("шинэ", "new")),
        "Марк+Загвар": (t("Загвар", "Model"), label((car["brand"], car["model"]))),
        "Марк": (t("Брэнд", "Brand"), car["brand"]),
        "Гүйлт": (t("Гүйлт", "Mileage"), f"{car['mileage']:,} {t('км', 'km')}"),
        "Монголд байгаа жил": (t("Монголд унасан хугацаа", "Time driven in Mongolia"), years(here) if here else t("унаагүй", "none")),
        "Мотор багтаамж": (t("Моторын хэмжээ", "Engine size"), f"{car['engine']:.1f} {t('л', 'L')}" if car.get("engine") else ""),
        "Төрөл": (t("Кузов", "Body type"), val(car.get("body", ""))),
        "Хөтлөгч": (t("Хөтлөгч", "Drivetrain"), val(car.get("drive", ""))),
        "Түлш": (t("Түлш", "Fuel"), val(car.get("fuel", ""))),
        "Хүрд": (t("Хүрд", "Steering"), val(car.get("steering", ""))),
        "Нөхцөл": (t("Нөхцөл", "Condition"), val(car.get("condition", ""))),
        "Лизинг": (t("Лизинг", "Leasing"), val(car.get("leasing", ""))),
        "Байршил": (t("Байршил", "Location"), val(car.get("city", ""))),
        "Гадна өнгө": (t("Гадна өнгө", "Colour"), val(car.get("color", ""))),
        "Дотор өнгө": (t("Дотор өнгө", "Interior colour"), val(car.get("interior", ""))),
        "Хурдны хайрцаг": (t("Хурдны хайрцаг", "Gearbox"), val(car.get("gearbox", ""))),
        "Хаалга": (t("Хаалга", "Doors"), ""),
        "Бусад шинж чанар": (t("Бусад бүх зүйл", "Everything else"), ""),
    }.get(name, (name, ""))


# ================================================================ «Үнэ мэдэх» гурван алхам
def pick_popular(k):
    begin(new_car(*k))


def pick_any():
    k = S[f"any_car_{S.lang}"]
    if k:
        begin(new_car(*k))


def step_choose():
    ui.welcome()
    with ui.panel("choose"):
        ui.steps(0)
        st.header(t("Ямар машин бэ?", "Which car is it?"))
        st.selectbox(t("Машинаа хайх", "Search for a car"), CARS, index=None, format_func=NAMES.get, key=f"any_car_{S.lang}", on_change=pick_any,
                     placeholder=t("Нэрийг нь бичнэ үү, жишээ нь Prius", "Type its name, for example Prius"), label_visibility="collapsed")
        ui.note(t("Эсвэл түгээмэл машинаас сонгоорой:", "Or pick a popular one:"))
        with st.container(horizontal=True, key="popular"):
            for k in POPULAR:
                st.button(label(k), key=f"pop_{label(k)}", on_click=pick_popular, args=(k,))
    with ui.panel("link"), st.form("import_form", border=False):
        st.subheader(t("Unegui дээр зар харж байна уу?", "Looking at an ad on Unegui?"))
        ui.note(t("Зарын холбоосыг хуулж тавибал машиныг нь бид бөглөнө.", "Paste the link and we will fill in the car for you."))
        a, b = st.columns([3, 1], vertical_alignment="bottom")
        url = a.text_input(t("Зарын холбоос", "Ad link"), placeholder="https://www.unegui.mn/adv/...", label_visibility="collapsed")
        sent = b.form_submit_button(t("Зарыг шалгах", "Check this ad"), type="primary", width="stretch")
        with st.expander(t("Зарын мэдээллийг мөн хуулж тавих (илүү нарийн)", "Paste the ad details too (more accurate)")):
            text = st.text_area(t("Зарын мэдээлэл", "Ad details"), height=100, label_visibility="collapsed",
                                placeholder=t("Зарын хуудаснаас «Явсан: 120000 км, Мотор багтаамж: 1.8 л, …» хэсгийг хуулна", "Copy the specification lines from the ad page"))
        if sent:
            got, _ = parse_ad(url.strip(), text, bundle)
            if got.get("model") in opt["brand_models"].get(got.get("brand"), []):
                known = {k: v for k, v in got.items() if k not in {"brand", "model"}}
                begin(new_car(got["brand"], got["model"], **known), ask=got.get("price"))
                S.from_ad = S.n
                st.rerun()
            st.error(t("Энэ холбоосоос машиныг таньсангүй. Дээрх хайлтаас машинаа сонгоорой.", "We could not recognise a car in this link. Please search for it above."))


def step_details():
    with ui.panel("details"):
        ui.steps(1)
        st.header(label((S.car["brand"], S.car["model"])))
        if S.get("from_ad") == S.n:
            ui.note(t("Зараас бөглөлөө. Зөв эсэхийг хараад үргэлжлүүлээрэй.", "Filled in from the ad. Check it and continue."))
        S.car = usage(S.car, S.n)
        ask_price(S.n)
        with st.container(key="nav"):
            a, b = st.columns([1, 2])
        a.button(t("Буцах", "Back"), on_click=go_to, args=(0,), width="stretch")
        b.button(t("Үнийг харах", "Show the price"), type="primary", on_click=go_to, args=(2,), width="stretch")


def step_result():
    # Засварын хэсэг баруун талд байрлах ч үр дүнгээс түрүүлж уншигдах ёстой
    left, right = st.columns([1.75, 1], gap="medium")
    with right, ui.panel("edit"):
        st.subheader(t("Өөрчилж үзэх", "Try changing it"))
        S.car = usage(S.car, S.n)
        ask_price(S.n)
        with st.expander(t("Нарийн үзүүлэлт", "More details")):
            ui.note(t("Энэ загварын түгээмэл утгаар бөглөсөн.", "Filled with the usual values for this model."))
            S.car = specs(S.car, S.n)
        st.button(t("Өөр машин үзэх", "Check another car"), on_click=go_to, args=(0,), width="stretch", icon=":material/search:")
    car, ask = S.car, S.ask
    r, rel = c_price(car), c_rel(car["brand"], car["model"])
    with left:
        with ui.panel("price"):
            ui.price_text(f"{title(car)}, {car['mileage']:,} {t('км', 'km')}", r, rel)
        ui.price_road(car, r, ask)
        if ask:
            ui.verdict(ask, r)
        ui.share(share_link(car, ask), f"{title(car)}: {ui.mil(r['price'])}")
        with ui.panel("why"):
            st.subheader(t("Энэ үнэ яаж гарсан бэ?", "How did we get this price?"))
            base, parts, _ = c_explain(car, 5)
            ui.note(t(f"Манай өгөгдлийн жишиг машин {ui.mil(base)}. Таны машиныг түүнээс юу үнэтэй (ногоон), "
                      "юу хямд (улбар шар) болгосон бэ:",
                      f"The baseline car in our data is {ui.mil(base)}. This is what makes yours worth more (green) or less (orange):"))
            ui.reasons([(*feature(n, car), v) for n, v, _ in parts])
    with ui.panel("similar"):
        near = similar_listings(car, bundle, n=8)
        st.subheader(t("Төстэй машин хэдээр зарагдаж байна вэ?", "What do similar cars sell for?"))
        if len(near):
            ui.note(t("2026 оны 11, 12-р сарын бодит зарууд. Дарвал зар нь нээгдэнэ, зарим нь аль хэдийн зарагдсан байж болно.",
                      "Real ads from November and December 2026. Click one to open it; some may already be sold."))
            ui.ads(near)
        else:
            ui.note(t("Төстэй зар олдсонгүй.", "No similar ads found."))
    with st.expander(t("Гүйлт нэмэгдвэл үнэ нь хэр буурах вэ?", "How much does mileage lower the price?"), icon=":material/trending_down:"):
        xs = sorted({*range(0, max(300_000, car["mileage"]) + 1, 20_000), car["mileage"]})
        P = c_many([{**car, "mileage": k} for k in xs])
        fig = go.Figure()
        fig.add_scatter(x=[k / 1000 for k in xs], y=P.price / 1e6, mode="lines", line=dict(color=ui.pal()["brand"], width=3),
                        hovertemplate=t("%{x:.0f} мянган км<br><b>%{y:,.1f} сая ₮</b>", "%{x:.0f}k km<br><b>₮%{y:,.1f}M</b>") + "<extra></extra>")
        fig.add_scatter(x=[car["mileage"] / 1000], y=[r["price"] / 1e6], mode="markers+text", hoverinfo="skip",
                        text=[t("<b>Таны машин</b>", "<b>Your car</b>")], textposition="top right" if car["mileage"] < 200_000 else "top left",
                        textfont=dict(color=ui.pal()["ink"], size=14),
                        marker=dict(size=16, color=ui.ORANGE, line=dict(color=ui.DEEP, width=2)))
        fig.update_xaxes(ticksuffix=t(" мян.км", "k km"), nticks=4, tickangle=0, showgrid=False)
        fig.update_yaxes(ticksuffix=t(" сая", "M"), nticks=5)
        ui.show(fig, 300, "km_curve")


# ================================================================ Хуудас
open_shared()
with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key="top"):
    ui.html(f'<div class="brand" role="heading" aria-level="1"><i></i><div><b>{t("Тах", "Takh")}</b>'
            f'<small>{t("Авто машины үнэ таамаглах систем", "Mongolia Car Price Estimator")}</small></div></div>')
    with st.container(horizontal=True, width="content", gap="small", key="prefs"):
        st.button("EN" if S.lang == "mn" else "МН", key="lang_btn", on_click=switch, args=("lang", "en" if S.lang == "mn" else "mn"),
                  help=t("Switch to English", "Монгол хэл рүү шилжих"))
        dark = S.theme == "dark"
        st.button("", key="theme_btn", icon=":material/light_mode:" if dark else ":material/dark_mode:", on_click=switch,
                  args=("theme", "light" if dark else "dark"),
                  help=t("Өдрийн горим", "Day mode") if dark else t("Шөнийн горим", "Night mode"))
ui.html('<div class="pattern"></div>')
tab_price, tab_duel, tab_deals, tab_about = st.tabs([t("Үнэ мэдэх", "Get a price"), t("Харьцуулах", "Compare"), t("Хямд зар", "Good deals"), t("Тухай", "About")])

with tab_price:
    [step_choose, step_details, step_result][S.setdefault("step", 0)]()

# ================================================================ Хоёр машин
with tab_duel:
    st.header(t("Хоёр машины аль нь үнэтэй вэ?", "Which of two cars is worth more?"))
    chosen = []
    for col, i in zip(st.columns(2, gap="medium"), (1, 2)):
        mine = S.get("car") if i == 1 else None
        taken = (S.car["brand"], S.car["model"]) if S.get("car") else POPULAR[1]
        with col, ui.panel(f"duel{i}"):
            tag = f"d{i}_{S.get('n', 0)}"
            start = (mine["brand"], mine["model"]) if mine else POPULAR[1] if i == 1 else next(
                k for k in POPULAR[1:] if k != taken)
            k = st.selectbox(t(f"{i}-р машин", f"Car {i}"), CARS, format_func=NAMES.get,
                             key=seed(f"{tag}_{S.lang}", S.get(f"kept_{tag}", start)))
            S[f"kept_{tag}"] = k  # хэл солиход сонголт хадгалагдана
            first = dict(mine) if mine and k == start else new_car(*k)
            chosen.append(usage(first, f"{tag}_{label(k)}"))
    a, b = chosen
    pa, pb = c_price(a), c_price(b)
    na, nb = title(a), title(b)
    ui.race([(a, na, pa["price"]), (b, nb, pb["price"])])
    gap = pb["price"] - pa["price"]
    with ui.panel("gap"):
        if abs(gap) < 1e5:
            st.subheader(t("Хоёр машин бараг ижил үнэтэй", "Both cars are worth about the same"))
        else:
            hi_car, lo_car = (b, a) if gap > 0 else (a, b)
            same = (a["brand"], a["model"]) == (b["brand"], b["model"])
            n_hi = 2 if gap > 0 else 1
            who = t(f"{n_hi}-р машин", f"Car {n_hi}") if same else label((hi_car["brand"], hi_car["model"]))
            st.subheader(t(f"{who} {ui.mil(abs(gap))}-өөр үнэтэй", f"{who} is worth {ui.mil(abs(gap))} more"))
            ui.note(t("Яагаад гэвэл (ногоон нь зөрүүг нэмсэн, улбар шар нь багасгасан):", "Here is why (green adds to the gap, orange reduces it):"))
            ui.reasons([(feature(n, hi_car)[0],
                         "" if feature(n, hi_car)[1] == feature(n, lo_car)[1]
                         else f"{feature(n, hi_car)[1]} / {feature(n, lo_car)[1]}", v)
                        for n, v in c_compare(lo_car, hi_car)[:6] if abs(v) >= 5e4])
        if pa["low"] <= pb["high"] and pb["low"] <= pa["high"]:
            ui.note(t("Энэ хоёрын ердийн үнийн хүрээ давхцдаг тул тодорхой хоёр зар дээр зөрүү өөр байж болно.", "Their usual price ranges overlap, so two specific ads may differ from this."))

# ================================================================ Хямд зарууд
with tab_deals:
    st.header(t("Тооцсон үнээсээ хямд зарууд", "Ads priced below our estimate"))
    ui.note(t("2026 оны 11, 12-р сарын зараас зах зээлийн үнээсээ доогуур байсныг нь түүв. Хэт хямд бол осол, эвдрэлтэй эсвэл "
              "зар нь алдаатай байж болзошгүй тул машиныг заавал биечлэн үзээрэй.",
              "Ads from November and December 2026 that were priced below the market. A very low price can mean damage, an accident or a "
              "mistake in the ad, so always inspect the car in person."))
    with ui.panel("filter"):
        f1, f2 = st.columns(2, gap="medium")
        budget = f1.slider(t("Хэдэн сая төгрөг хүртэл?", "What is your budget?"), 10, 300, 300, step=5, format=t("%d сая ₮", "₮%dM"), key="budget")
        brands = f2.multiselect(t("Ямар марк?", "Which brand?"), sorted(opt["brand_models"], key=lambda x: -int((L.brand == x).sum())),
                                placeholder=t("Бүх марк", "All brands"), key="brands")
    # Ховор болон «Бусад» загварын үнэлгээ найдваргүй тул оруулахгүй
    enough = pd.Series([MODEL_N[k] >= 3 for k in zip(L.brand, L.model)], index=L.index)
    D = L[(L.price < L.low) & enough & (L.model != OTHER)]
    if budget < 300:
        D = D[D.price <= budget * 1e6]
    if brands:
        D = D[D.brand.isin(brands)]
    if len(D):
        D = D.assign(g=D.price / D.pred).sort_values("g")
        more = len(D) > 12
        ui.note(t(f"{len(D)} зар олдлоо" + (", хамгийн хямд 12-ыг харуулав." if more else "."),
                  f"{len(D)} found" + (", showing the 12 best." if more else ".")))
        ui.ads(D.head(12))
    else:
        st.info(t("Ийм зар олдсонгүй. Төсвөө нэмэх эсвэл өөр марк сонгож үзээрэй.", "No ads match. Try a higher budget or another brand."))

# ================================================================ Найдвартай байдал
with tab_about:
    tm = M["test_metrics"]
    st.header(t("Энэ үнэд хэр итгэж болох вэ?", "How far can you trust this price?"))
    with ui.panel("quality"):
        ui.stats([(t(f"10 зарын {round(M['within']['20'] * 10)}", f"{round(M['within']['20'] * 10)} in 10 ads"), t("нь бидний тооцсон үнээс 20%-иас бага зөрсөн", "were within 20% of our estimate")),
                  (f"{tm['Медиан APE %']:.0f}%", t("ердийн зөрүү (голч алдаа)", "typical (median) error")),
                  (f"{M['n_rows']:,}", t("зар дээр суралцсан, 2026 оны 11, 12-р сар", "ads used for training, November–December 2026"))])
        ui.note(t("Программын урьд нь хараагүй зарууд дээр шалгасан үр дүн.", "Measured on ads the model had never seen."))
    with ui.panel("rare"):
        st.subheader(t("Түгээмэл машинд сайн, ховор машинд муу", "Good for common cars, weak for rare ones"))
        ui.note(t("Ижил машины зар олон байх тусам үнийг нь зөв тооцно.", "The more ads there are for a model, the better the estimate."))
        rows = []
        for lv, text in (("Өндөр", t("20-оос олон зартай", "20 or more ads")), ("Дунд", t("3–19 зартай", "3–19 ads")), ("Бага", t("1–2 зартай", "1–2 ads"))):
            q = next(x for x in (c_rel(*k) for k in MODEL_N) if x["level"] == lv)
            rows.append((f"{q['median_ape']:.0f}%", t(f"ердийн зөрүү, {text} загвар", f"typical error, models with {text}")))
        ui.stats(rows)
    with ui.panel("not"):
        st.subheader(t("Юуг мэдэхгүй вэ?", "What we cannot know"))
        st.markdown(t("- Машины эвдрэл, осол, засвар\n- Тухайн үеийн ханш, эрэлтийн өөрчлөлт\n"
                      "- Эцсийн тохирсон үнэ. Бид зөвхөн **зарын** үнэ дээр суралцсан",
                      "- Damage, accidents and repairs\n- Changes in exchange rates and demand\n"
                      "- The final agreed price. We only learned from **asking** prices"))
    with st.expander(t("Мэргэжлийн хүнд: загвар, хэмжүүр", "For specialists: models and metrics"), icon=":material/science:"):
        cv = next(x for x in M["tuned_results"] if x["Загвар"] == M["selected_model"])
        cover, cv_r2, cv_mape = f"{M['conformal']['test_coverage']:.0%}", f"{cv['CV R²']:.2f}", f"{cv['CV MAPE %']:.1f}%"
        st.markdown(t(f"""
- **Ансамбль**: RandomizedSearchCV-ээр тааруулсан XGBoost, LightGBM, CatBoost-ийн дундаж
- **Monotonic хязгаарлалт**: нас, гүйлт нэмэгдэхэд үнэ өсөхгүй
- **Mondrian conformal prediction**: үнийн хүрээ, тестийн хамралт {cover} (зорилт 80%)
- **SHAP**: үнэд юу нөлөөлснийг задална
- Тест: R² {tm['R2']:.2f}, MAPE {tm['MAPE %']:.1f}%. Repeated 5×3 CV: log үнийн R² {cv_r2}, MAPE {cv_mape}""", f"""
- **Ensemble**: average of XGBoost, LightGBM and CatBoost, tuned with RandomizedSearchCV
- **Monotonic constraints**: price never rises with age or mileage
- **Mondrian conformal prediction**: price ranges, {cover} test coverage (80% target)
- **SHAP**: explains what moved the price
- Test: R² {tm['R2']:.2f}, MAPE {tm['MAPE %']:.1f}%. Repeated 5×3 CV: R² on log price {cv_r2}, MAPE {cv_mape}"""))
        cols = {"Загвар": t("Загвар", "Model"), "CV R²": "CV R²", "CV MAPE %": "CV MAPE %", "Тест R2": t("Тест R²", "Test R²"),
                "Тест MAPE %": t("Тест MAPE %", "Test MAPE %")}
        for name, key in ((t("Тааруулсан загварууд", "Tuned models"), "tuned_results"), (t("Анхны 7 загвар", "First 7 models"), "baseline_results")):
            st.markdown(f"**{name}**")
            T = pd.DataFrame(M[key])[list(cols)].replace({"Ансамбль (Voting)": t("Ансамбль (Voting)", "Ensemble (Voting)")})
            st.table(T.rename(columns=cols).set_index(cols["Загвар"]).style.format("{:.2f}"))
        g = st.columns(2)
        for i, (f, cap) in enumerate([
                ("07_model_comparison", t("Загваруудын харьцуулалт", "Model comparison")), ("12_monotonic_demo", t("Monotonic хязгаарлалт", "Monotonic constraints")),
                ("09_feature_importance", t("SHAP, шинж чанарын ач холбогдол", "SHAP feature importance")), ("11_shap_beeswarm", "SHAP beeswarm"),
                ("14_conformal_intervals", t("Conformal интервал", "Conformal intervals")), ("08_actual_vs_pred", t("Бодит ба таамагласан үнэ", "Actual vs predicted price"))]):
            if (FIG_DIR / f"{f}.png").exists():
                g[i % 2].image(str(FIG_DIR / f"{f}.png"), caption=cap, width="stretch")

ui.html('<div class="pattern" style="margin-top: 1.4rem"></div><div class="foot">' + t(
    "Үнэ нь 2026 оны 11, 12-р сарын зарын үнэд суурилсан таамаглал бөгөөд албан ёсны үнэлгээ, санхүүгийн зөвлөгөө биш. "
    "Энэ төсөл unegui.mn-тэй албан ёсны холбоогүй.",
    "Prices are estimates based on ads from November and December 2026, not an official valuation or financial advice. "
    "This project is not affiliated with unegui.mn.") + "</div>")
