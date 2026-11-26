"""
Авто машины үнэ таамаглах вэб апп.
Ажиллуулах:  streamlit run app/app.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from predict import explain, load_bundle, predict_many, predict_price, similar_listings  # noqa: E402

st.set_page_config(page_title="Машины үнэ таамаглагч", page_icon="🚗", layout="wide",
                   initial_sidebar_state="expanded")

BLUE, GREEN, RED, AMBER, GREY = "#2f6db5", "#2e9e5b", "#d1442f", "#e0a030", "#8a96a3"
FIG_DIR = ROOT / "reports" / "figures"

st.markdown("""
<style>
.block-container {padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1300px;}
h1, h2, h3 {letter-spacing: -0.01em;}
.hero {background: linear-gradient(135deg, #1f4f8f 0%, #2f6db5 60%, #3f86d4 100%);
       color: #fff; border-radius: 18px; padding: 26px 30px; box-shadow: 0 8px 24px rgba(31,79,143,.25);}
.hero .car {font-size: 1.05rem; opacity: .9; margin-bottom: 4px;}
.hero .price {font-size: 2.9rem; font-weight: 750; line-height: 1.1; margin: 4px 0 10px;}
.hero .range {font-size: 1rem; opacity: .95;}
.hero .range b {font-weight: 700;}
.card {background: #f3f6fa; border-radius: 14px; padding: 16px 18px; height: 100%; border: 1px solid #e4e9f0;}
.card .lbl {font-size: .82rem; color: #5b6774; text-transform: uppercase; letter-spacing: .04em;}
.card .val {font-size: 1.45rem; font-weight: 700; color: #1c2733; margin-top: 2px;}
.card .sub {font-size: .85rem; color: #5b6774; margin-top: 2px;}
.badge {display: inline-block; padding: 6px 14px; border-radius: 999px; font-weight: 650; font-size: .95rem;}
.badge.good {background: #e3f4ea; color: #1e7a45;} .badge.fair {background: #fdf3dc; color: #8a6210;}
.badge.bad {background: #fbe5e1; color: #a8321f;}
.muted {color: #5b6774; font-size: .9rem;}
section[data-testid="stSidebar"] {background: #f3f6fa;}
section[data-testid="stSidebar"] h2 {font-size: 1.15rem;}
</style>
""", unsafe_allow_html=True)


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
mil = lambda x: f"{x/1e6:,.1f} сая ₮"


def card(label, value, sub=""):
    st.markdown(f'<div class="card"><div class="lbl">{label}</div><div class="val">{value}</div>'
                f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def style_fig(fig, h=340):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="white",
                      font=dict(family="sans-serif", size=13), legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
    fig.update_xaxes(showgrid=True, gridcolor="#eef1f5", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="#eef1f5", zeroline=False)
    return fig


# ================================================================ Sidebar: оролт
with st.sidebar:
    st.markdown("## 🚘 Машины мэдээлэл")
    brands = sorted(opt["brand_models"])
    brand = st.selectbox("Марк", brands, index=brands.index("Toyota"))
    models = opt["brand_models"][brand]
    model = st.selectbox("Загвар", models, index=models.index("Prius 41") if "Prius 41" in models else 0)
    d = bundle["defaults"].get(f"{brand} {model}", {})
    c1, c2 = st.columns(2)
    year = c1.number_input("Үйлдвэрлэсэн он", 1990, 2026, 2015)
    import_year = c2.number_input("Орж ирсэн он", int(year), 2026, 2026,
                                  help="Монголд орж ирсэн он. Зарын ~48% нь 2026 онд орж ирсэн (Монголд унаагүй) "
                                       "машин бөгөөд эдгээр нь Монголд олон жил унасан машинаас үнэтэй байдаг.")
    mileage = st.number_input("Гүйлт (км)", 0, 1_000_000, 120_000, step=5_000)

    def pick(label, key, default, container=st):
        o = opt[key]
        return container.selectbox(label, o, index=o.index(default) if default in o else 0,
                                   key=f"{key}_{brand}_{model}")

    with st.expander("⚙️ Техникийн үзүүлэлт", expanded=False):
        st.caption("Загвар сонгоход түгээмэл утгаар автоматаар бөглөгдөнө.")
        engine = st.number_input("Мотор багтаамж (л)", 0.0, 8.0, float(d.get("engine") or 2.0), step=0.1,
                                 key=f"eng_{brand}_{model}")
        fuel = pick("Түлш", "fuel", d.get("fuel", "Бензин"))
        gearbox = pick("Хурдны хайрцаг", "gearbox", "Автомат")
        drive = pick("Хөтлөгч", "drive", d.get("drive"))
        body = pick("Төрөл", "body", d.get("body"))
        steering = pick("Хүрдний байрлал", "steering", d.get("steering", "Буруу"))
        doors = st.selectbox("Хаалга", [2, 3, 4, 5, 6], index=[2, 3, 4, 5, 6].index(int(d.get("doors") or 5)),
                             key=f"doors_{brand}_{model}")
    with st.expander("🎨 Нэмэлт мэдээлэл", expanded=False):
        color = pick("Гадна өнгө", "color", "Цагаан")
        interior = pick("Дотор өнгө", "interior", "Хар")
        condition = pick("Нөхцөл", "condition", "Тодорхойгүй")
        leasing = pick("Лизинг", "leasing", "Тодорхойгүй")
        city = pick("Хот / аймаг", "city", "Улаанбаатар")
        district = pick("Дүүрэг", "district", "Хан-Уул")

    st.markdown("## 💰 Зарын үнэ шалгах")
    asking = st.number_input("Зарын үнэ (сая ₮) — заавал биш", 0.0, 2000.0, 0.0, step=1.0,
                             help="Зарагдаж буй үнийг оруулбал зах зээлийн үнэтэй харьцуулна.")
    st.markdown('<p class="muted">unegui.mn-ийн 1,318 зар дээр сургасан XGBoost + LightGBM + CatBoost ансамбль.</p>',
                unsafe_allow_html=True)

car = dict(brand=brand, model=model, year=year, import_year=import_year, mileage=mileage, engine=engine,
           fuel=fuel, gearbox=gearbox, drive=drive, body=body, steering=steering, doors=doors, color=color,
           interior=interior, condition=condition, leasing=leasing, city=city, district=district)
r = predict_price(car, bundle)

st.title("Авто машины үнэ таамаглах систем")
tab_pred, tab_cmp, tab_model, tab_data = st.tabs(
    ["📊 Үнэлгээ", "🔍 Зах зээлийн харьцуулалт", "🧠 Загварын тухай", "📈 Өгөгдөл судлах"])

# ================================================================ 1. Үнэлгээ
with tab_pred:
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        st.markdown(f"""<div class="hero"><div class="car">{brand} {model} · {year} он · {mileage:,} км</div>
            <div class="price">{mil(r['price'])}</div>
            <div class="range">80% магадлалтай хүрээ: <b>{mil(r['low'])}</b> — <b>{mil(r['high'])}</b></div></div>""",
                    unsafe_allow_html=True)
    with right:
        n_same = int(((L.brand == brand) & (L.model == model)).sum())
        a, b = st.columns(2)
        with a:
            card("Ижил загварын зар", f"{n_same}", "өгөгдөлд")
        with b:
            card("Интервал", f"{(r['low']/r['price']-1)*100:.0f}% / +{(r['high']/r['price']-1)*100:.0f}%",
                 "conformal, сегментэд тохирсон")
        st.write("")
        if r["known_model"]:
            st.success("✅ Энэ загвар өгөгдөлд хангалттай байгаа тул таамаглал найдвартай.")
        else:
            st.warning("⚠️ Энэ загвар өгөгдөлд 3-аас цөөн удаа гарсан тул маркийн ерөнхий түвшинд таамагласан — "
                       "алдаа их байж болно.")

    # --- Зарын үнийн шалгалт
    if asking > 0:
        ask = asking * 1e6
        diff = (ask - r["price"]) / r["price"] * 100
        if ask < r["low"]:
            cls, txt = "good", f"🟢 Зах зээлээс хямд — таамаглалаас {abs(diff):.0f}% доогуур"
        elif ask > r["high"]:
            cls, txt = "bad", f"🔴 Зах зээлээс үнэтэй — таамаглалаас {diff:.0f}% дээгүүр"
        else:
            cls, txt = "fair", f"🟡 Зах зээлийн үнэд — таамаглалаас {diff:+.0f}%"
        st.write("")
        st.markdown(f'<span class="badge {cls}">{txt}</span>', unsafe_allow_html=True)
        lo_x = min(r["low"], ask) * 0.85 / 1e6
        hi_x = max(r["high"], ask) * 1.15 / 1e6
        fig = go.Figure()
        fig.add_shape(type="rect", x0=lo_x, x1=r["low"] / 1e6, y0=0, y1=1, fillcolor="#e3f4ea", line_width=0, layer="below")
        fig.add_shape(type="rect", x0=r["low"] / 1e6, x1=r["high"] / 1e6, y0=0, y1=1, fillcolor="#fdf3dc", line_width=0, layer="below")
        fig.add_shape(type="rect", x0=r["high"] / 1e6, x1=hi_x, y0=0, y1=1, fillcolor="#fbe5e1", line_width=0, layer="below")
        fig.add_trace(go.Scatter(x=[r["price"] / 1e6], y=[0.5], mode="markers+text", marker=dict(size=16, color=BLUE, symbol="diamond"),
                                 text=["Таамаглал"], textposition="top center", name="Таамаглал"))
        fig.add_trace(go.Scatter(x=[ask / 1e6], y=[0.5], mode="markers+text", marker=dict(size=18, color="#1c2733", symbol="triangle-down"),
                                 text=["Зарын үнэ"], textposition="bottom center", name="Зарын үнэ"))
        fig.update_yaxes(visible=False, range=[0, 1]); fig.update_xaxes(title="сая ₮", range=[lo_x, hi_x])
        st.plotly_chart(style_fig(fig, 170).update_layout(showlegend=False, margin=dict(t=10, b=10)),
                        use_container_width=True)

    st.write("")
    c1, c2 = st.columns([1.1, 1], gap="large")
    # --- SHAP waterfall
    with c1:
        st.subheader("Үнэ хэрхэн бүрдэв?")
        base_p, steps, final_p = explain(car, bundle)
        fig = go.Figure(go.Waterfall(
            orientation="h",
            measure=["absolute"] + ["relative"] * len(steps) + ["total"],
            y=["Дундаж машин"] + [s[0] for s in steps] + ["Таамаглал"],
            x=[base_p / 1e6] + [s[1] / 1e6 for s in steps] + [final_p / 1e6],
            text=[f"{base_p/1e6:.1f}"] + [f"{s[1]/1e6:+.1f}" for s in steps] + [f"{final_p/1e6:.1f}"],
            textposition="outside",
            increasing=dict(marker=dict(color=GREEN)), decreasing=dict(marker=dict(color=RED)),
            totals=dict(marker=dict(color=BLUE)), connector=dict(line=dict(color="#c9d1db", width=1))))
        fig.update_yaxes(autorange="reversed"); fig.update_xaxes(title="сая ₮")
        st.plotly_chart(style_fig(fig, 420).update_layout(showlegend=False), use_container_width=True)
        st.caption("SHAP аргаар: өгөгдлийн дундаж машинаас эхлээд шинж чанар бүр үнийг хэдэн сая ₮-өөр "
                   "өсгөж (ногоон) эсвэл бууруулж (улаан) байгааг харуулна.")

    # --- Мэдрэмжийн шинжилгээ
    with c2:
        st.subheader("Гүйлт ба оноос хамаарах үнэ")
        km = np.arange(0, 300_001, 20_000)
        dk = predict_many([{**car, "mileage": int(k)} for k in km], bundle)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=km / 1000, y=dk.high / 1e6, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=km / 1000, y=dk.low / 1e6, fill="tonexty", fillcolor="rgba(47,109,181,.15)",
                                 mode="lines", line=dict(width=0), name="80% хүрээ"))
        fig.add_trace(go.Scatter(x=km / 1000, y=dk.price / 1e6, mode="lines", line=dict(color=BLUE, width=3), name="Таамаглал"))
        fig.add_trace(go.Scatter(x=[mileage / 1000], y=[r["price"] / 1e6], mode="markers",
                                 marker=dict(size=12, color="#1c2733"), name="Таны машин"))
        fig.update_xaxes(title="Гүйлт (мянган км)"); fig.update_yaxes(title="сая ₮")
        st.plotly_chart(style_fig(fig, 270).update_layout(margin=dict(t=30)), use_container_width=True)

        yrs_data = L[(L.brand == brand) & (L.model == model)].year
        y0 = int(min(yrs_data.min() if len(yrs_data) else year, year)) - 1
        y1 = min(int(max(yrs_data.max() if len(yrs_data) else year, year)) + 1, 2026)
        yrs = np.arange(y0, y1 + 1)
        dy = predict_many([{**car, "year": int(y), "import_year": max(int(import_year), int(y))} for y in yrs], bundle)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=yrs, y=dy.high / 1e6, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=yrs, y=dy.low / 1e6, fill="tonexty", fillcolor="rgba(47,109,181,.15)",
                                 mode="lines", line=dict(width=0), name="80% хүрээ"))
        fig.add_trace(go.Scatter(x=yrs, y=dy.price / 1e6, line=dict(color=BLUE, width=3), mode="lines+markers", name="Таамаглал"))
        fig.add_trace(go.Scatter(x=[year], y=[r["price"] / 1e6], mode="markers", marker=dict(size=12, color="#1c2733"),
                                 name="Таны машин"))
        fig.update_xaxes(title="Үйлдвэрлэсэн он", dtick=1); fig.update_yaxes(title="сая ₮")
        st.plotly_chart(style_fig(fig, 250).update_layout(margin=dict(t=10), showlegend=False), use_container_width=True)
        st.caption("Monotonic хязгаарлалтын ачаар гүйлт нэмэгдэх, машин хуучрах тусам үнэ заавал буурна.")

# ================================================================ 2. Харьцуулалт
with tab_cmp:
    sim = similar_listings(car, bundle)
    st.subheader(f"Ижил төстэй {len(sim)} зар")
    st.markdown('<p class="muted">«Загварын үнэлгээ» нь тухайн зарыг сургалтдаа хараагүй загварын '
                '(out-of-fold) таамаглал тул зарын үнийг шударгаар үнэлнэ.</p>', unsafe_allow_html=True)
    if len(sim):
        verdict = np.where(sim.price < sim.low, "🟢 Хямд", np.where(sim.price > sim.high, "🔴 Үнэтэй", "🟡 Зохистой"))
        view = pd.DataFrame({
            "Машин": sim.brand + " " + sim.model, "Он": sim.year, "Гүйлт (км)": sim.mileage,
            "Зарын үнэ (сая ₮)": sim.price / 1e6, "Загварын үнэлгээ (сая ₮)": sim.pred / 1e6,
            "Зөрүү %": (sim.price - sim.pred) / sim.pred * 100, "Дүгнэлт": verdict, "Зар": sim.url})
        st.dataframe(view, hide_index=True, use_container_width=True, column_config={
            "Гүйлт (км)": st.column_config.NumberColumn(format="%d"),
            "Зарын үнэ (сая ₮)": st.column_config.NumberColumn(format="%.1f"),
            "Загварын үнэлгээ (сая ₮)": st.column_config.NumberColumn(format="%.1f"),
            "Зөрүү %": st.column_config.NumberColumn(format="%+.0f%%"),
            "Зар": st.column_config.LinkColumn(display_text="unegui.mn ↗")})
        fig = px.scatter(sim.assign(Үнэ=sim.price / 1e6, Гүйлт=sim.mileage / 1000), x="Гүйлт", y="Үнэ",
                         hover_data={"year": True}, color_discrete_sequence=[GREY])
        fig.update_traces(marker=dict(size=11, opacity=.75), name="Зарууд", showlegend=True)
        fig.add_trace(go.Scatter(x=[mileage / 1000], y=[r["price"] / 1e6], mode="markers",
                                 marker=dict(size=18, color=BLUE, symbol="star"), name="Таны машин (таамаглал)"))
        if asking > 0:
            fig.add_trace(go.Scatter(x=[mileage / 1000], y=[asking], mode="markers",
                                     marker=dict(size=14, color="#1c2733", symbol="triangle-down"), name="Зарын үнэ"))
        fig.update_xaxes(title="Гүйлт (мянган км)"); fig.update_yaxes(title="Үнэ (сая ₮)")
        st.plotly_chart(style_fig(fig, 380), use_container_width=True)
    else:
        st.info("Өгөгдөлд ижил төстэй зар олдсонгүй.")

# ================================================================ 3. Загварын тухай
with tab_model:
    tm = M["test_metrics"]
    best_cv = next(x for x in M["tuned_results"] if x["Загвар"] == M["selected_model"])
    st.subheader(f"Сонгосон загвар: {M['selected_model']}")
    k = st.columns(4)
    with k[0]:
        card("CV MAPE", f"{best_cv['CV MAPE %']:.1f}%", f"± {best_cv['CV MAPE ±']:.1f} (5×3 repeated CV)")
    with k[1]:
        card("Тест медиан алдаа", f"{tm['Медиан APE %']:.1f}%", f"Тест MAPE {tm['MAPE %']:.1f}%")
    with k[2]:
        card("Тест R²", f"{tm['R2']:.3f}", f"CV R² (log) {best_cv['CV R²']:.3f}")
    with k[3]:
        card("Интервалын хамралт", f"{M['conformal']['test_coverage']:.0%}", "зорилт 80% (conformal)")
    st.write("")
    st.markdown("""
**Ашигласан аргууд**
- **Monotonic хязгаарлалт** — нас, гүйлт өсөхөд үнэ заавал буурна.
- **Repeated 5×3 K-Fold** — 15 удаагийн үнэлгээний дундаж ± хазайлт.
- **XGBoost + LightGBM + CatBoost ансамбль** — RandomizedSearchCV-ээр тааруулсан.
- **Mondrian conformal prediction** — үнийн сегмент бүрт тохирсон 80%-ийн интервал.
- **SHAP** — таамаглал бүрийг шинж чанарын хувь нэмэрт задална.""")
    cols = ["Загвар", "CV R²", "CV R² ±", "CV MAPE %", "CV MAPE ±", "Тест R2", "Тест MAPE %"]
    fmt = {c: "{:.3f}" for c in cols[1:]}
    st.markdown("**Тааруулсан загварууд ба ансамбль**")
    st.dataframe(pd.DataFrame(M["tuned_results"])[cols].set_index("Загвар").style.format(fmt), use_container_width=True)
    st.markdown("**Анхны 7 загварын харьцуулалт**")
    st.dataframe(pd.DataFrame(M["baseline_results"])[cols].set_index("Загвар").style.format(fmt), use_container_width=True)
    st.markdown("**Monotonic хязгаарлалтын нөлөө**")
    st.dataframe(pd.DataFrame(M["monotonic"]).set_index(["Загвар", "Төрөл"]).round(1), use_container_width=True)
    g1, g2 = st.columns(2)
    for col, (f, cap) in zip([g1, g2, g1, g2, g1, g2], [
            ("07_model_comparison", "Загваруудын харьцуулалт"), ("12_monotonic_demo", "Monotonic хязгаарлалт"),
            ("09_feature_importance", "SHAP — шинж чанарын ач холбогдол"), ("11_shap_beeswarm", "SHAP beeswarm"),
            ("14_conformal_intervals", "Conformal интервал"), ("08_actual_vs_pred", "Бодит ба таамагласан үнэ")]):
        if (FIG_DIR / f"{f}.png").exists():
            col.image(str(FIG_DIR / f"{f}.png"), caption=cap, use_container_width=True)

# ================================================================ 4. Өгөгдөл судлах
with tab_data:
    f1, f2, f3 = st.columns([2, 2, 1.4])
    top_brands = L.brand.value_counts().index.tolist()
    sel_b = f1.multiselect("Марк", top_brands, default=[], placeholder="Бүх марк")
    sel_f = f2.multiselect("Түлш", sorted(L.fuel.unique()), default=[], placeholder="Бүх түлш")
    yr = f3.slider("Он", int(L.year.min()), int(L.year.max()), (2005, 2026))
    D = L[L.year.between(*yr)]
    if sel_b:
        D = D[D.brand.isin(sel_b)]
    if sel_f:
        D = D[D.fuel.isin(sel_f)]
    k = st.columns(4)
    with k[0]:
        card("Зарын тоо", f"{len(D):,}")
    with k[1]:
        card("Медиан үнэ", mil(D.price.median()) if len(D) else "—")
    with k[2]:
        card("Медиан гүйлт", f"{D.mileage.median():,.0f} км" if len(D) else "—")
    with k[3]:
        card("Медиан он", f"{D.year.median():.0f}" if len(D) else "—")
    st.write("")
    if len(D):
        c1, c2 = st.columns(2)
        Dp = D.assign(Үнэ=D.price / 1e6, Машин=D.brand + " " + D.model)
        top8 = Dp.brand.value_counts().index[:8]
        Dp["Марк "] = np.where(Dp.brand.isin(top8), Dp.brand, "Бусад")
        pal = ["#2f6db5", "#e07b39", "#2e9e5b", "#d1442f", "#8e5bb5", "#17a2b8", "#b8860b", "#e377c2"]
        cmap = {b_: pal[i % len(pal)] for i, b_ in enumerate(top8)}; cmap["Бусад"] = "#b0b8c1"
        fig = px.scatter(Dp, x="year", y="Үнэ", color="Марк ", log_y=True, hover_name="Машин",
                         hover_data={"mileage": ":,", "year": True}, opacity=.75, color_discrete_map=cmap,
                         category_orders={"Марк ": list(top8) + ["Бусад"]})
        fig.update_xaxes(title="Үйлдвэрлэсэн он"); fig.update_yaxes(title="Үнэ (сая ₮, log)")
        c1.plotly_chart(style_fig(fig, 380).update_layout(title="Он ба үнэ"), use_container_width=True)
        tm_ = Dp.groupby("Машин").agg(n=("Үнэ", "size"), med=("Үнэ", "median")).query("n >= 3").sort_values("n").tail(15)
        fig = px.bar(tm_, x="n", y=tm_.index, orientation="h", color="med", color_continuous_scale="Blues",
                     labels={"n": "Зарын тоо", "y": "", "med": "Медиан (сая ₮)"})
        c2.plotly_chart(style_fig(fig, 380).update_layout(title="Түгээмэл загварууд"), use_container_width=True)

        st.subheader("🏷️ Зах зээлийн үнээс хамгийн хямд зарууд")
        st.markdown('<p class="muted">Зарын үнэ нь загварын 80% интервалын доод хязгаараас доогуур байгаа зарууд '
                    '(out-of-fold үнэлгээгээр). Машины техникийн байдлыг заавал шалгаарай.</p>', unsafe_allow_html=True)
        deals = D[D.price < D.low].assign(gap=lambda x: (x.price - x.pred) / x.pred * 100).sort_values("gap").head(15)
        st.dataframe(pd.DataFrame({
            "Машин": deals.brand + " " + deals.model, "Он": deals.year, "Гүйлт (км)": deals.mileage,
            "Зарын үнэ (сая ₮)": deals.price / 1e6, "Загварын үнэлгээ (сая ₮)": deals.pred / 1e6,
            "Зөрүү %": deals.gap, "Зар": deals.url}), hide_index=True, use_container_width=True, column_config={
            "Гүйлт (км)": st.column_config.NumberColumn(format="%d"),
            "Зарын үнэ (сая ₮)": st.column_config.NumberColumn(format="%.1f"),
            "Загварын үнэлгээ (сая ₮)": st.column_config.NumberColumn(format="%.1f"),
            "Зөрүү %": st.column_config.NumberColumn(format="%.0f%%"),
            "Зар": st.column_config.LinkColumn(display_text="unegui.mn ↗")})
