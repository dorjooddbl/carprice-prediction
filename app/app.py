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

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "app")]
import ui  # noqa: E402
from ad_parser import parse_ad  # noqa: E402
from predict import (compare_cars, explain, load_bundle, predict_many, predict_price, reliability,  # noqa: E402
                     similar_listings)

st.set_page_config(page_title="Машины үнэ мэдэх", page_icon=str(ROOT / "app" / "static" / "icon.png"), layout="wide",
                   initial_sidebar_state="collapsed")
ui.html(ui.CSS)
FIG_DIR = ROOT / "reports" / "figures"
THIS_YEAR = 2026  # өгөгдөл цуглуулсан он; загвар насыг үүнээс тооцдог тул өгөгдөл шинэчлэхэд хамт солино
DATA_DATE = "2026 оны 11-р сар"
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
S = st.session_state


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
    return f"{k[0]} (бусад загвар)" if k[1] == OTHER else f"{k[0]} {k[1]}"


def title(car):
    return f"{label((car['brand'], car['model']))}, {car['year']} он"


def new_car(brand, model, **known):
    """Загварын түгээмэл утгаар бөглөсөн машин; known нь зараас уншсан утгууд."""
    X = L[(L.brand == brand) & (L.model == model)]
    km = X.mileage.median()
    car = dict(bundle["defaults"].get(f"{brand} {model}", {}))
    car = {k: v for k, v in car.items() if not missing(v)}
    car.update(brand=brand, model=model, year=int(X.year.median()) if len(X) else 2015, import_year=THIS_YEAR,
               mileage=120_000 if missing(km) else int(km))
    car.update({k: v for k, v in known.items() if k != "price" and not missing(v)})
    car["year"] = clip(int(car["year"]), 1990, THIS_YEAR)
    car["import_year"] = clip(int(car["import_year"]), car["year"], THIS_YEAR)
    car["mileage"] = clip(int(round(car["mileage"] / 5000) * 5000), 0, 500_000)
    return car


def begin(car, ask=None, step=1):
    S.update(car=car, ask=ask, step=step, n=S.get("n", 0) + 1)


def go_to(step):
    S.step = step


def seed(key, value):
    S.setdefault(key, value)
    return key


def usage(car, key):
    """Он, гүйлт, Монголд унасан эсэх. Өөрчилсөн шинэ dict буцаана."""
    car = dict(car)
    ys = [*L[(L.brand == car["brand"]) & (L.model == car["model"])].year, car["year"]]
    lo, hi = max(int(min(ys)) - 3, 1990), min(int(max(ys)) + 3, THIS_YEAR)
    # Хүрээ нь машины эхний оноос хамаарах тул key тогтвортой байхын тулд нэг удаа тогтооно
    lo, hi = S.setdefault(f"span_{key}", (lo, hi))
    if lo < hi:
        car["year"] = st.slider("Хэдэн онд үйлдвэрлэсэн бэ?", lo, hi, key=seed(f"year_{key}", clip(car["year"], lo, hi)))
    km = st.slider("Хэдэн км явсан бэ?", 0, 500, step=5, format="%d мянган км",
                   key=seed(f"km_{key}", car["mileage"] // 1000))
    car["mileage"] = km * 1000
    if car["year"] >= THIS_YEAR:  # энэ оны машин зөвхөн энэ онд орж ирсэн байж болно
        car["import_year"] = THIS_YEAR
        return car
    new, used = "Үгүй, шинэ орж ирсэн", "Тийм"
    ans = st.segmented_control("Монголд унаж байсан уу?", [new, used], required=True,
                               key=seed(f"used_{key}", new if car["import_year"] >= THIS_YEAR else used))
    if ans == new:
        car["import_year"] = THIS_YEAR
    elif car["year"] == THIS_YEAR - 1:
        car["import_year"] = car["year"]
    else:
        y = car["year"]
        start = car["import_year"] if car["import_year"] < THIS_YEAR else THIS_YEAR - 3
        k = seed(f"imp_{key}", start)
        S[k] = clip(S[k], y, THIS_YEAR - 1)
        car["import_year"] = st.slider("Хэдэн онд Монголд орж ирсэн бэ?", y, THIS_YEAR - 1, key=k)
    return car


def ask_price(key):
    """Зарын үнэ (₮) эсвэл None."""
    v = st.number_input("Хэдээр зарж байна вэ? (сая ₮)", 0.1, 3000.0, step=1.0, format="%.1f",
                        key=seed(f"ask_{key}", S.ask / 1e6 if S.get("ask") else None), placeholder="Мэдэхгүй бол хоосон орхиорой",
                        help="Жишээ нь 32 сая төгрөг бол 32 гэж бичнэ. Оруулбал хямд, үнэтэйг нь хэлнэ.")
    S.ask = v * 1e6 if v else None


def specs(car, key):
    """Мотор, хөтлөгч зэрэг нарийн үзүүлэлт."""
    car = dict(car)

    def one(text, field, fallback):
        o = opt[field]
        cur = car.get(field) if car.get(field) in o else fallback if fallback in o else o[0]
        car[field] = st.selectbox(text, o, key=seed(f"{field}_{key}", cur))
    if car.get("fuel") != "Цахилгаан":
        car["engine"] = st.number_input("Мотор (литр)", 0.0, 8.0, step=0.1, format="%.1f",
                                        key=seed(f"engine_{key}", clip(float(car.get("engine") or 2.0), 0.0, 8.0)))
    one("Түлш", "fuel", "Бензин")
    one("Хөтлөгч", "drive", "Урдаа FWD")
    one("Төрөл", "body", "Суудлын тэрэг")
    one("Хүрд", "steering", "Буруу")
    one("Хурдны хайрцаг", "gearbox", "Автомат")
    one("Гадна өнгө", "color", "Цагаан")
    one("Нөхцөл", "condition", "Тодорхойгүй")
    one("Лизинг", "leasing", "Тодорхойгүй")
    one("Хот, аймаг", "city", "Улаанбаатар")
    if car["city"] == "Улаанбаатар":  # дүүрэг зөвхөн УБ-д утгатай
        car["district"] = car.get("district") if car.get("district") in opt["district"] else "Хан-Уул"
    else:
        car["district"] = "Хөдөө орон нутаг"
    return car


def feature(name, car):
    """Загварын шинж чанарын нэрийг энгийн үгээр → (нэр, энэ машины утга)."""
    here = THIS_YEAR - car["import_year"]
    return {
        "Нас": ("Машины нас", f"{THIS_YEAR - car['year']} жил" if car["year"] < THIS_YEAR else "шинэ"),
        "Марк+Загвар": ("Загвар", label((car["brand"], car["model"]))),
        "Марк": ("Брэнд", car["brand"]),
        "Гүйлт": ("Гүйлт", f"{car['mileage']:,} км"),
        "Монголд байгаа жил": ("Монголд унасан хугацаа", f"{here} жил" if here else "унаагүй"),
        "Мотор багтаамж": ("Моторын хэмжээ", f"{car['engine']:.1f} л" if car.get("engine") else ""),
        "Төрөл": ("Кузов", car.get("body", "")), "Хөтлөгч": ("Хөтлөгч", car.get("drive", "")),
        "Түлш": ("Түлш", car.get("fuel", "")), "Хүрд": ("Хүрд", car.get("steering", "")),
        "Бусад шинж чанар": ("Бусад бүх зүйл", ""),
    }.get(name, (name, ""))


# ================================================================ «Үнэ мэдэх» гурван алхам
def pick_popular(k):
    begin(new_car(*k))


def pick_any():
    if S.any_car:
        begin(new_car(*S.any_car))


def step_choose():
    ui.welcome()
    with ui.panel("choose"):
        ui.steps(0)
        st.header("Ямар машин бэ?")
        st.selectbox("Машинаа хайх", CARS, index=None, format_func=label, key="any_car", on_change=pick_any,
                     placeholder="Нэрийг нь бичнэ үү, жишээ нь Prius", label_visibility="collapsed")
        ui.note("Эсвэл түгээмэл машинаас сонгоорой:")
        with st.container(horizontal=True, key="popular"):
            for k in POPULAR:
                st.button(label(k), key=f"pop_{label(k)}", on_click=pick_popular, args=(k,))
    with ui.panel("link"), st.form("import_form", border=False):
        st.subheader("Unegui дээр зар харж байна уу?")
        ui.note("Зарын холбоосыг хуулж тавибал машиныг нь бид бөглөнө.")
        a, b = st.columns([3, 1], vertical_alignment="bottom")
        url = a.text_input("Зарын холбоос", placeholder="https://www.unegui.mn/adv/...", label_visibility="collapsed")
        sent = b.form_submit_button("Зарыг шалгах", type="primary", width="stretch")
        with st.expander("Зарын мэдээллийг мөн хуулж тавих (илүү нарийн)"):
            text = st.text_area("Зарын мэдээлэл", height=100, label_visibility="collapsed",
                                placeholder="Зарын хуудаснаас «Явсан: 120000 км, Мотор багтаамж: 1.8 л, …» хэсгийг хуулна")
        if sent:
            got, _ = parse_ad(url.strip(), text, bundle)
            if got.get("model") in opt["brand_models"].get(got.get("brand"), []):
                known = {k: v for k, v in got.items() if k not in {"brand", "model"}}
                begin(new_car(got["brand"], got["model"], **known), ask=got.get("price"))
                S.from_ad = S.n
                st.rerun()
            st.error("Энэ холбоосоос машиныг таньсангүй. Дээрх хайлтаас машинаа сонгоорой.")


def step_details():
    with ui.panel("details"):
        ui.steps(1)
        st.header(label((S.car["brand"], S.car["model"])))
        if S.get("from_ad") == S.n:
            ui.note("Зараас бөглөлөө. Зөв эсэхийг хараад үргэлжлүүлээрэй.")
        S.car = usage(S.car, S.n)
        ask_price(S.n)
        a, b = st.columns([1, 2])
        a.button("Буцах", on_click=go_to, args=(0,), width="stretch")
        b.button("Үнийг харах", type="primary", on_click=go_to, args=(2,), width="stretch")


def step_result():
    # Засварын хэсэг баруун талд байрлах ч үр дүнгээс түрүүлж уншигдах ёстой
    left, right = st.columns([1.75, 1], gap="medium")
    with right, ui.panel("edit"):
        st.subheader("Өөрчилж үзэх")
        S.car = usage(S.car, S.n)
        ask_price(S.n)
        with st.expander("Нарийн үзүүлэлт"):
            ui.note("Энэ загварын түгээмэл утгаар бөглөсөн.")
            S.car = specs(S.car, S.n)
        st.button("Өөр машин үзэх", on_click=go_to, args=(0,), width="stretch", icon=":material/search:")
    car, ask = S.car, S.ask
    r, rel = c_price(car), c_rel(car["brand"], car["model"])
    with left:
        with ui.panel("price"):
            ui.price_text(f"{title(car)}, {car['mileage']:,} км", r, rel)
        ui.price_road(car, r, ask)
        if ask:
            ui.verdict(ask, r)
        with ui.panel("why"):
            st.subheader("Энэ үнэ яаж гарсан бэ?")
            base, parts, _ = c_explain(car, 5)
            ui.note(f"Манай өгөгдлийн жишиг машин {ui.mil(base)}. Таны машиныг түүнээс юу үнэтэй (цэнхэр), "
                    "юу хямд (улаан) болгосон бэ:")
            ui.reasons([(*feature(n, car), v) for n, v, _ in parts])
    with ui.panel("similar"):
        near = similar_listings(car, bundle, n=8)
        st.subheader("Төстэй машин хэдээр зарагдаж байна вэ?")
        if len(near):
            ui.note(f"{DATA_DATE}ын бодит зарууд. Дарвал зар нь нээгдэнэ, зарим нь аль хэдийн зарагдсан байж болно.")
            ui.ads(near)
        else:
            ui.note("Төстэй зар олдсонгүй.")
    with st.expander("Гүйлт нэмэгдвэл үнэ нь хэр буурах вэ?", icon=":material/trending_down:"):
        xs = sorted({*range(0, max(300_000, car["mileage"]) + 1, 20_000), car["mileage"]})
        P = c_many([{**car, "mileage": k} for k in xs])
        fig = go.Figure()
        fig.add_scatter(x=[k / 1000 for k in xs], y=P.price / 1e6, mode="lines", line=dict(color=ui.BLUE, width=3),
                        hovertemplate="%{x:.0f} мянган км<br><b>%{y:,.1f} сая ₮</b><extra></extra>")
        fig.add_scatter(x=[car["mileage"] / 1000], y=[r["price"] / 1e6], mode="markers+text", hoverinfo="skip",
                        text=["<b>Таны машин</b>"], textposition="top right" if car["mileage"] < 200_000 else "top left",
                        textfont=dict(color=ui.INK, size=14),
                        marker=dict(size=16, color="#ffc21a", line=dict(color=ui.INK, width=2)))
        fig.update_xaxes(ticksuffix=" мян.км", nticks=4, tickangle=0, showgrid=False)
        fig.update_yaxes(ticksuffix=" сая", nticks=5)
        ui.show(fig, 300, "km_curve")


# ================================================================ Хуудас
ui.html('<div class="brand" role="heading" aria-level="1"><i></i>Авто машины үнэ таамаглах систем</div>')
tab_price, tab_duel, tab_deals, tab_about = st.tabs(["Үнэ мэдэх", "Харьцуулах", "Хямд зар", "Тухай"])

with tab_price:
    [step_choose, step_details, step_result][S.setdefault("step", 0)]()

# ================================================================ Хоёр машин
with tab_duel:
    st.header("Хоёр машины аль нь үнэтэй вэ?")
    chosen = []
    for col, i in zip(st.columns(2, gap="medium"), (1, 2)):
        mine = S.get("car") if i == 1 else None
        taken = (S.car["brand"], S.car["model"]) if S.get("car") else POPULAR[1]
        with col, ui.panel(f"duel{i}"):
            tag = f"d{i}_{S.get('n', 0)}"
            start = (mine["brand"], mine["model"]) if mine else POPULAR[1] if i == 1 else next(
                k for k in POPULAR[1:] if k != taken)
            k = st.selectbox(f"{i}-р машин", CARS, format_func=label, key=seed(tag, start))
            first = dict(mine) if mine and k == start else new_car(*k)
            chosen.append(usage(first, f"{tag}_{label(k)}"))
    a, b = chosen
    pa, pb = c_price(a), c_price(b)
    na, nb = title(a), title(b)
    ui.race([(a, na, pa["price"]), (b, nb, pb["price"])])
    gap = pb["price"] - pa["price"]
    with ui.panel("gap"):
        if abs(gap) < 1e5:
            st.subheader("Хоёр машин бараг ижил үнэтэй")
        else:
            hi_car, lo_car = (b, a) if gap > 0 else (a, b)
            same = (a["brand"], a["model"]) == (b["brand"], b["model"])
            who = f"{2 if gap > 0 else 1}-р машин" if same else label((hi_car["brand"], hi_car["model"]))
            st.subheader(f"{who} {ui.mil(abs(gap))}-өөр үнэтэй")
            ui.note("Яагаад гэвэл (цэнхэр нь зөрүүг нэмсэн, улаан нь багасгасан):")
            ui.reasons([(feature(n, hi_car)[0],
                         "" if feature(n, hi_car)[1] == feature(n, lo_car)[1]
                         else f"{feature(n, hi_car)[1]} / {feature(n, lo_car)[1]}", v)
                        for n, v in c_compare(lo_car, hi_car)[:6] if abs(v) >= 5e4])
        if pa["low"] <= pb["high"] and pb["low"] <= pa["high"]:
            ui.note("Энэ хоёрын ердийн үнийн хүрээ давхцдаг тул тодорхой хоёр зар дээр зөрүү өөр байж болно.")

# ================================================================ Хямд зарууд
with tab_deals:
    st.header("Тооцсон үнээсээ хямд зарууд")
    ui.note(f"{DATA_DATE}ын зараас зах зээлийн үнээсээ доогуур байсныг нь түүв. Хэт хямд бол осол, эвдрэлтэй эсвэл "
            "зар нь алдаатай байж болзошгүй тул машиныг заавал биечлэн үзээрэй.")
    with ui.panel("filter"):
        f1, f2 = st.columns(2, gap="medium")
        budget = f1.slider("Хэдэн сая төгрөг хүртэл?", 10, 300, 300, step=5, format="%d сая ₮", key="budget")
        brands = f2.multiselect("Ямар марк?", sorted(opt["brand_models"], key=lambda x: -int((L.brand == x).sum())),
                                placeholder="Бүх марк", key="brands")
    # Ховор болон «Бусад» загварын үнэлгээ найдваргүй тул оруулахгүй
    enough = pd.Series([MODEL_N[k] >= 3 for k in zip(L.brand, L.model)], index=L.index)
    D = L[(L.price < L.low) & enough & (L.model != OTHER)]
    if budget < 300:
        D = D[D.price <= budget * 1e6]
    if brands:
        D = D[D.brand.isin(brands)]
    if len(D):
        D = D.assign(g=D.price / D.pred).sort_values("g")
        ui.note(f"{len(D)} зар олдлоо" + (", хамгийн хямд 12-ыг харуулав." if len(D) > 12 else "."))
        ui.ads(D.head(12))
    else:
        st.info("Ийм зар олдсонгүй. Төсвөө нэмэх эсвэл өөр марк сонгож үзээрэй.")

# ================================================================ Найдвартай байдал
with tab_about:
    tm = M["test_metrics"]
    st.header("Энэ үнэд хэр итгэж болох вэ?")
    with ui.panel("quality"):
        ui.stats([(f"10 зарын {round(M['within']['20'] * 10)}", "нь бидний тооцсон үнээс 20%-иас бага зөрсөн"),
                  (f"{tm['Медиан APE %']:.0f}%", "ердийн зөрүү (голч алдаа)"),
                  (f"{M['n_rows']:,} зар", f"дээр суралцсан, {DATA_DATE}")])
        ui.note("Программын урьд нь хараагүй зарууд дээр шалгасан үр дүн.")
    with ui.panel("rare"):
        st.subheader("Түгээмэл машинд сайн, ховор машинд муу")
        ui.note("Ижил машины зар олон байх тусам үнийг нь зөв тооцно.")
        rows = []
        for lv, text in (("Өндөр", "20-оос олон зартай"), ("Дунд", "3–19 зартай"), ("Бага", "1–2 зартай")):
            q = next(x for x in (c_rel(*k) for k in MODEL_N) if x["level"] == lv)
            rows.append((f"{q['median_ape']:.0f}%", f"ердийн зөрүү, {text} загвар"))
        ui.stats(rows)
    with ui.panel("not"):
        st.subheader("Юуг мэдэхгүй вэ?")
        st.markdown("- Машины эвдрэл, осол, засвар\n- Тухайн үеийн ханш, эрэлтийн өөрчлөлт\n"
                    "- Эцсийн тохирсон үнэ. Бид зөвхөн **зарын** үнэ дээр суралцсан")
    with st.expander("Мэргэжлийн хүнд: загвар, хэмжүүр", icon=":material/science:"):
        cv = next(x for x in M["tuned_results"] if x["Загвар"] == M["selected_model"])
        st.markdown(f"""
- **{M['selected_model']}**: RandomizedSearchCV-ээр тааруулсан XGBoost, LightGBM, CatBoost-ийн дундаж
- **Monotonic хязгаарлалт**: нас, гүйлт нэмэгдэхэд үнэ өсөхгүй
- **Mondrian conformal prediction**: үнийн хүрээ, тестийн хамралт {M['conformal']['test_coverage']:.0%} (зорилт 80%)
- **SHAP**: үнэд юу нөлөөлснийг задална
- Тест: R² {tm['R2']:.2f}, MAPE {tm['MAPE %']:.1f}%. Repeated 5×3 CV: log үнийн R² {cv['CV R²']:.2f} ± {cv['CV R² ±']:.2f}, MAPE {cv['CV MAPE %']:.1f}% ± {cv['CV MAPE ±']:.1f}""")
        cols = ["Загвар", "CV R²", "CV R² ±", "CV MAPE %", "CV MAPE ±", "Тест R2", "Тест MAPE %"]
        for name, key in (("Тааруулсан загварууд", "tuned_results"), ("Анхны 7 загвар", "baseline_results")):
            st.markdown(f"**{name}**")
            st.dataframe(pd.DataFrame(M[key])[cols].set_index("Загвар").style.format("{:.3f}"), width="stretch")
        st.markdown("**Monotonic хязгаарлалтын нөлөө**")
        st.dataframe(pd.DataFrame(M["monotonic"]).set_index(["Загвар", "Төрөл"]).round(1), width="stretch")
        g = st.columns(2)
        for i, (f, cap) in enumerate([
                ("07_model_comparison", "Загваруудын харьцуулалт"), ("12_monotonic_demo", "Monotonic хязгаарлалт"),
                ("09_feature_importance", "SHAP, шинж чанарын ач холбогдол"), ("11_shap_beeswarm", "SHAP beeswarm"),
                ("14_conformal_intervals", "Conformal интервал"), ("08_actual_vs_pred", "Бодит ба таамагласан үнэ")]):
            if (FIG_DIR / f"{f}.png").exists():
                g[i % 2].image(str(FIG_DIR / f"{f}.png"), caption=cap, width="stretch")

ui.html(f"""<div class="foot">Үнэ нь {DATA_DATE}ын зарын үнэд суурилсан таамаглал бөгөөд албан ёсны үнэлгээ, санхүүгийн
зөвлөгөө биш. Энэ төсөл unegui.mn-тэй албан ёсны холбоогүй.</div>""")
