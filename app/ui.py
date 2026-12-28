"""Аппын харагдах байдал: CSS, хөдөлгөөн, зураг (тал, зам, машин), HTML бүрдлүүд."""
from html import escape
from urllib.parse import quote

import streamlit as st

INK, MUTED, LINE = "#1f2a33", "#55636f", "#e2e8ec"
BLUE = "#2370cd"
FONT = "Golos Text, sans-serif"

# ---------------------------------------------------------------- Зургууд (SVG → CSS background)
BODIES = {  # баруун тийш харсан машины хажуу тал
    "sedan": ("M6 42V31Q6 25 14 24L30 22L44 10Q47 8 52 8H72Q78 8 82 12L93 22L108 25Q115 27 115 34V42Z",
              "M37 22L47 13H59V22ZM63 13H72Q76 13 79 16L85 22H63Z"),
    "suv": ("M6 42V16Q6 7 16 6H74Q80 6 84 11L93 21L109 24Q115 26 115 33V42Z",
            "M14 12H34V22H14ZM38 12H58V22H38ZM62 12H74Q77 12 79 15L85 22H62Z"),
    "family": ("M6 42V25Q8 10 24 8H64Q73 8 80 12L98 23L110 27Q115 29 115 35V42Z",
               "M15 22Q18 13 26 13H38V22ZM42 13H60V22H42ZM64 13Q71 13 77 17L85 22H64Z"),
}
BODY_KIND = {"Жийп": "suv", "Гэр бүлийн": "family", "Суудлын тэрэг": "sedan"}


def uri(svg):
    return f'url("data:image/svg+xml,{quote(svg)}")'


def car_svg(kind, color):
    path, glass = BODIES[kind]
    wheel = ('<g class="w"><circle cx="{x}" cy="43" r="9.5" fill="#15191d"/><circle cx="{x}" cy="43" r="5" fill="#d5dce1"/>'
             '<path d="M{x} 38v10M{a} 43h10" stroke="#15191d" stroke-width="1.6"/></g>')
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 54"><style>'
               '.w{transform-box:fill-box;transform-origin:center;animation:s .45s linear 4}'
               '@keyframes s{to{transform:rotate(360deg)}}'
               '@media (prefers-reduced-motion:reduce){.w{animation:none}}</style>'
               f'<path d="{path}" fill="{color}"/><path d="{glass}" fill="#23323e"/>'
               '<path d="M6 35H115" stroke="#000" stroke-opacity=".14" stroke-width="2"/>'
               '<rect x="109" y="28" width="6" height="5" rx="2" fill="#fff6d0"/><rect x="6" y="27" width="4" height="6" rx="1.5" fill="#d8392f"/>'
               + wheel.format(x=30, a=25) + wheel.format(x=91, a=86) + '</svg>')


HILLS = uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 130" preserveAspectRatio="none">'
            '<path d="M0 74Q120 18 260 60Q400 6 560 58Q700 24 820 62Q980 2 1200 66V130H0Z" fill="#a9c3d3"/>'
            '<path d="M0 92Q170 48 360 84T760 74T1200 88V130H0Z" fill="#9cc47c"/>'
            '<path d="M0 110Q260 76 560 104T1200 98V130H0Z" fill="#7fb05e"/></svg>')
CLOUD = uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 40"><path d="M22 38a12 12 0 0 1 0-24 18 18 0 0 1 34-6 '
            '14 14 0 0 1 24 8 11 11 0 0 1 8 22Z" fill="#fff"/></svg>')

CAR_CSS = "".join(f".car.{k}.{n} {{background-image: {car_svg(k, c)};}}\n"
                  for k in BODIES for n, c in (("one", "#ffc21a"), ("two", "#f4f7f9")))

CSS = f"""
<style>
/* Фонтыг дотроо агуулсан тул интернэтгүй ажиллана. ₮ тэмдэгт системийн фонтоор гарна. */
@font-face {{font-family: "Golos Text"; src: url("app/static/GolosText.ttf") format("truetype"); font-weight: 400 900; font-display: swap;}}
{CAR_CSS}
.sky {{background-image: {CLOUD}, {CLOUD}, {HILLS}, linear-gradient(#a8d8f3, #e4f4fb);}}
""" + """
@property --v {syntax: "<integer>"; inherits: false; initial-value: 0;}
.stApp {background: #eef4f7;}
header[data-testid="stHeader"] {background: transparent;}
.block-container {padding: 1.4rem 1.5rem 4rem; max-width: 1120px;}
div[data-testid="stMarkdownContainer"] {margin-bottom: 0 !important;}
h2 {font-size: 1.75rem !important; font-weight: 750 !important; letter-spacing: -.02em; line-height: 1.2 !important; padding: 0 !important;}
h3 {font-size: 1.2rem !important; font-weight: 700 !important; padding: 0 !important;}

.brand {font-size: 1.05rem; font-weight: 700; display: flex; align-items: center; gap: 10px;}
.brand i {width: 34px; height: 34px; background: url("app/static/icon.png") center/cover;}
button[role="tab"] p {font-size: 1.05rem !important; font-weight: 600;}
.note {color: #55636f; font-size: 1rem; line-height: 1.5; max-width: 68ch; margin: 0;}
.foot {color: #55636f; font-size: .85rem; line-height: 1.55; max-width: 90ch; padding-top: 1.4rem;}

/* Самбар, товч: хуруугаар дарахад амар том хэмжээ */
div[class*="st-key-panel_"] {background: #fff; border-radius: 18px; padding: 24px 26px; animation: rise .45s ease-out both;}
div[data-testid="stExpander"] details {background: #fff; border-radius: 14px;}
.stButton button, .stFormSubmitButton button, .stLinkButton a {min-height: 48px; border-radius: 12px; font-weight: 600;
  transition: transform .15s, background-color .15s, border-color .15s;}
.stButton button:hover, .stFormSubmitButton button:hover {transform: translateY(-2px);}
.stButton button:active {transform: translateY(0) scale(.98);}
button[kind="primary"], button[kind="primaryFormSubmit"] {background: #ffc21a !important; border-color: #ffc21a !important; color: #1f2a33 !important;}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover {background: #ffd04d !important;}
button[kind="primary"] p {font-size: 1.1rem; font-weight: 700;}
div[data-baseweb="select"] > div, div[data-testid="stTextInputRootElement"], div[data-testid="stNumberInputContainer"] {min-height: 50px; border-radius: 12px;}

/* Алхмын заалт */
.steps {display: flex; gap: 8px; align-items: center; color: #55636f; font-size: .92rem;}
.steps i {width: 34px; height: 7px; border-radius: 9px; background: #d3dde3; transition: background-color .4s;}
.steps i.on {background: #ffc21a;}

/* Тал, зам, машин */
.scene {position: relative; overflow: hidden; border-radius: 18px; animation: rise .45s ease-out both;}
.sky {height: 190px; background-repeat: no-repeat; background-size: 110px 38px, 76px 26px, 100% 92px, 100% 100%;
      background-position: 82% 22px, 20% 46px, 0 100%, 0 0;}
.sky.tall {height: 240px; background-position: 97% 84px, 84% 112px, 0 100%, 0 0;}
div[data-testid="stWidgetLabel"] p {font-size: 1.02rem; font-weight: 550;}
.road {position: relative; height: 62px; background: #2d363d;}
.road::after {content: ""; position: absolute; left: 0; right: 0; bottom: 14px; height: 5px;
              background: repeating-linear-gradient(90deg, #ffc21a 0 34px, transparent 34px 60px);}
.car {position: absolute; z-index: 3; width: 124px; height: 56px; bottom: 26px; background: center/contain no-repeat;
      left: clamp(56px, calc(var(--p) * 1%), calc(100% - 64px)); transform: translateX(-50%); transition: left .9s cubic-bezier(.3,.9,.3,1);
      animation: drive 1.7s cubic-bezier(.2,.8,.25,1) both;}
@keyframes drive {from {left: -20%;}}
@keyframes rise {from {opacity: 0; transform: translateY(12px);}}
.say {position: absolute; z-index: 4; bottom: 94px; left: calc(var(--p) * 1%); transform: translateX(calc(var(--p) * -1%));
      background: #1f2a33; color: #fff; border-radius: 10px; padding: 6px 13px; font-weight: 600; white-space: nowrap; font-size: .98rem;
      transition: left .9s cubic-bezier(.3,.9,.3,1), transform .9s cubic-bezier(.3,.9,.3,1); animation: rise .4s 1.1s ease-out both;}
.zones {display: grid; grid-template-columns: 27fr 46fr 27fr; text-align: center; font-weight: 700; line-height: 1.3;}
.zones div {padding: 12px 6px; font-size: 1rem;}
.zones span {display: block; font-weight: 450; font-size: .88rem;}
.zones .good {background: #cdeccb; color: #14501c;} .zones .fair {background: #d5e6fa; color: #123f78;} .zones .bad {background: #fbd9d3; color: #86251a;}
.pitch {position: absolute; top: 26px; left: 30px; right: 30px; color: #16303f;}
.pitch b {display: block; font-size: clamp(1.65rem, 4.6vw, 2.7rem); font-weight: 800; letter-spacing: -.03em; line-height: 1.1;}
.pitch span {display: block; font-size: 1.08rem; margin-top: 8px;}

/* Үнэ */
.price .what {color: #55636f; font-size: 1.05rem;}
.price .num {font-size: clamp(3.1rem, 9vw, 5rem); font-weight: 800; letter-spacing: -.04em; line-height: 1.05; margin: 4px 0 8px;}
.price .num .n {--v: var(--to); counter-reset: v var(--v); transition: --v .8s ease-out; animation: count 1.1s ease-out;}
.price .num .n::before {content: counter(v);}
@keyframes count {from {--v: 0;}}
.price .num small {font-size: .4em; font-weight: 600; letter-spacing: 0; margin-left: .25em; color: #55636f;}
.price p {margin: 0; font-size: 1.1rem; line-height: 1.5;}
.trust {display: flex; gap: 12px; align-items: baseline; line-height: 1.45; margin-top: 14px; color: #55636f; font-size: .95rem;}
.trust em {display: flex; gap: 4px; font-style: normal;}
.trust em i {width: 11px; height: 11px; border-radius: 50%; background: #d3dde3;} .trust em i.on {background: #2f8f3e;}
.trust.mid em i.on {background: #c98a00;} .trust.low em i.on {background: #cf4030;}
.verdict {border-radius: 14px; padding: 16px 20px; font-size: 1.05rem; line-height: 1.5; animation: rise .4s ease-out both;}
.verdict b {display: block; font-size: 1.35rem; font-weight: 750;}
.verdict.good {background: #cdeccb; color: #14501c;} .verdict.fair {background: #d5e6fa; color: #123f78;} .verdict.bad {background: #fbd9d3; color: #86251a;}

/* Нөлөөллийн мөрүүд */
.why {display: grid; gap: 13px;}
.why .row {display: grid; grid-template-columns: minmax(130px, 1.1fr) 2fr 84px; gap: 14px; align-items: center;}
.why .row span {color: #55636f; font-size: .9rem; display: block;}
.why .bar {height: 16px; background: #eef2f5; border-radius: 8px; overflow: hidden;}
.why .bar i {display: block; height: 100%; border-radius: 8px; width: calc(var(--w) * 1%); transition: width .6s; animation: grow .9s ease-out both;}
@keyframes grow {from {width: 0;}}
.why .up i {background: #2370cd;} .why .down i {background: #dc5a3c;}
.why .val {font-weight: 700; text-align: right; white-space: nowrap;}

/* Зарын карт */
.ads {display: grid; grid-template-columns: repeat(auto-fill, minmax(225px, 1fr)); gap: 14px;}
.ads a {display: block; background: #fff; border: 1px solid #dbe4e9; border-radius: 14px; padding: 15px 17px; color: #1f2a33 !important;
        text-decoration: none !important; transition: transform .18s, border-color .18s;}
.ads a:hover {transform: translateY(-3px); border-color: #1f2a33;}
.ads a:focus-visible {outline: 3px solid #2370cd; outline-offset: 2px;}
.ads b {display: block; font-size: 1.35rem; font-weight: 750; letter-spacing: -.02em;}
.ads .t {font-weight: 600;} .ads .m {color: #55636f; font-size: .92rem;}
.ads .tag {display: inline-block; margin: 9px 0 0; padding: 3px 10px; border-radius: 7px; font-size: .88rem; font-weight: 600;}
.tag.good {background: #cdeccb; color: #14501c;} .tag.fair {background: #d5e6fa; color: #123f78;} .tag.bad {background: #fbd9d3; color: #86251a;}

.stats {display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 18px 28px;}
.stats b {display: block; font-size: 1.9rem; font-weight: 750; letter-spacing: -.02em;}
.stats span {color: #55636f; line-height: 1.4; display: block;}

@media (max-width: 640px) {
  .block-container {padding: 1rem .8rem 3rem;}
  div[class*="st-key-panel_"] {padding: 18px 16px; border-radius: 16px;}
  .pitch {left: 18px; right: 18px; top: 20px;}
  .sky.tall {background-size: 0 0, 0 0, 100% 92px, 100% 100%;}
  .car {width: 96px; height: 44px;} .say {bottom: 82px;}
  .zones div {font-size: .88rem; padding: 10px 4px;} .zones span {font-size: .8rem;}
  .why .row {grid-template-columns: 1fr auto; gap: 5px 10px;} .why .bar {grid-column: 1 / -1; grid-row: 2;}
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {animation: none !important; transition: none !important;}
}
</style>
"""


def html(body):
    """Мөрийн эхний зайг арилгана, эс бөгөөс markdown кодын блок гэж ойлгоно."""
    st.markdown(body if "<style>" in body else "".join(ln.strip() + " " for ln in body.splitlines()),
                unsafe_allow_html=True)


def mil(x):
    """Хүн уншихад амар: 25.6 сая, харин 100 саяас дээш бол бүхлээр."""
    m = x / 1e6
    return f"{m:,.0f} сая ₮" if m >= 100 else f"{m:,.1f} сая ₮"


def span(r):
    return f"{mil(r['low']).removesuffix(' сая ₮')}–{mil(r['high'])}"


def note(text):
    html(f'<p class="note">{text}</p>')


def panel(key):
    return st.container(key=f"panel_{key}")


def steps(now):
    names = ["Машинаа сонгох", "Он, гүйлт", "Үнэ"]
    html(f'<div class="steps">{"".join(f"<i class={chr(34)}on{chr(34)}></i>" if i <= now else "<i></i>" for i in range(3))}'
         f'<span>{now + 1}-р алхам: {names[now]}</span></div>')


def welcome():
    html("""<div class="scene"><div class="sky tall"></div><div class="road"><div class="car family one" style="--p: 72"></div></div>
    <div class="pitch"><b>Энэ машин хэдэн төгрөгийн үнэтэй вэ?</b><span>Хоёр асуултад хариулаад зах зээлийн үнийг нь мэдээрэй.</span></div></div>""")


def kind_of(car):
    return BODY_KIND.get(car.get("body"), "sedan")


def judge(ask, r):
    """Зарын үнийг хүрээтэй харьцуулах → (css анги, дүгнэлт)."""
    if ask < r["low"]:
        return "good", "Хямд байна"
    if ask > r["high"]:
        return "bad", "Үнэтэй байна"
    return "fair", "Зах зээлийн үнэдээ байна"


def price_road(car, r, ask):
    """Машин замын аль хэсэгт зогссоноор үнэ хямд, үнэтэйг харуулна.
    Зах зээлийн хүрээ үргэлж замын 27–73%-д байна."""
    v = ask or r["price"]
    p = max(9, min(91, 27 + (v - r["low"]) / (r["high"] - r["low"]) * 46))
    label = f"Зарын үнэ {mil(ask)}" if ask else f"Таны машин {mil(v)}"
    html(f"""<div class="scene"><div class="sky"></div><div class="road">
    <div class="car {kind_of(car)} one" style="--p: {p:.1f}"></div><div class="say" style="--p: {p:.1f}">{label}</div></div>
    <div class="zones"><div class="good">Хямд<span>{mil(r['low'])}-с доош</span></div>
    <div class="fair">Зах зээлийн үнэ<span>{span(r)}</span></div>
    <div class="bad">Үнэтэй<span>{mil(r['high'])}-с дээш</span></div></div></div>""")


def price_text(title, r, rel):
    whole, tenth = divmod(round(r["price"] / 1e5), 10)
    css, dots, trust = {
        "Өндөр": ("", 3, "Найдвартай таамаглал"),
        "Дунд": ("mid", 2, "Дунд зэргийн найдвартай"),
        "Бага": ("low", 1, "Найдвар багатай, зөвхөн баримжаа болгоорой")}[rel["level"]]
    basis = (f"ижил загварын {rel['n']} зартай харьцуулсан, ердийн алдаа {rel['median_ape']:.0f}% орчим"
             if rel["n"] else "ижил загварын зар олдоогүй")
    dot = "".join(f'<i class="{"on" if i < dots else ""}"></i>' for i in range(3))
    html(f"""<div class="price"><div class="what">{escape(title)}</div>
    <div class="num" role="text" aria-label="{mil(r['price'])}"><span class="n" style="--to: {whole}"></span>.{tenth}<small>сая ₮</small></div>
    <p>Ийм машин ихэвчлэн <b>{span(r)}</b>-ийн хооронд зарагддаг.</p>
    <div class="trust {css}"><em>{dot}</em><span>{trust}: {basis}.</span></div></div>""")


def verdict(ask, r):
    cls, text = judge(ask, r)
    diff = ask - r["price"]
    if abs(diff) / r["price"] < .02:
        body = "Бидний тооцсон үнэтэй бараг ижил."
    else:
        body = f"Бидний тооцсон үнээс {mil(abs(diff))}-өөр {'өндөр' if diff > 0 else 'бага'}."
    tip = {"good": " Яагаад хямд байгааг асууж, машиныг биечлэн сайн үзээрэй.",
           "fair": "", "bad": " Үнэ тохирч үзэх эсвэл доорх төстэй заруудтай харьцуулаарай."}[cls]
    html(f'<div class="verdict {cls}"><b>{text}</b>{body}{tip}</div>')


def reasons(rows):
    """rows: [(нэр, тайлбар, ₮)] → өсгөсөн / бууруулсан мөрүүд."""
    top = max([abs(v) for *_, v in rows] + [1])
    out = ""
    for name, detail, v in rows:
        sub = f"<span>{escape(detail)}</span>" if detail else ""
        out += (f'<div class="row"><div>{escape(name)}{sub}</div><div class="bar {"up" if v >= 0 else "down"}">'
                f'<i style="--w: {max(abs(v) / top * 100, 2):.0f}"></i></div>'
                f'<div class="val">{"+" if v >= 0 else "−"}{abs(v) / 1e6:,.1f} сая</div></div>')
    html(f'<div class="why">{out}</div>')


def ads(D):
    """Зарын картууд. Карт бүхэлдээ unegui.mn рүү холбоостой."""
    out = ""
    for x in D.itertuples():
        gap = (x.price - x.pred) / x.pred * 100
        cls = "good" if x.price < x.low else "bad" if x.price > x.high else "fair"
        tag = {"good": f"Тооцсон үнээс {abs(gap):.0f}% хямд", "bad": f"Тооцсон үнээс {gap:.0f}% үнэтэй",
               "fair": "Зах зээлийн үнэд"}[cls]
        km = "гүйлт тодорхойгүй" if x.mileage != x.mileage else f"{x.mileage:,.0f} км"
        out += (f'<a href="{escape(x.url)}" target="_blank" rel="noopener"><b>{mil(x.price)}</b>'
                f'<div class="t">{escape(x.brand)} {escape(x.model)}</div><div class="m">{x.year} он, {km}</div>'
                f'<div class="tag {cls}">{tag}</div></a>')
    html(f'<div class="ads">{out}</div>')


def race(cars):
    """Хоёр машин үнийнхээ хэмжээгээр урагшилна. cars: [(car, нэр, үнэ)]"""
    top = max(p for *_, p in cars)
    lanes = "".join(
        f'<div class="road" style="height: 104px; border-top: 2px solid #46525b">'
        f'<div class="car {kind_of(c)} {n}" style="--p: {14 + p / top * 74:.1f}"></div>'
        f'<div class="say" style="--p: 3; bottom: 66px; background: none; padding: 0">{escape(name)}: {mil(p)}</div></div>'
        for (c, name, p), n in zip(cars, ("one", "two")))
    html(f'<div class="scene"><div class="sky" style="height: 96px"></div>{lanes}</div>')


def stats(items):
    html('<div class="stats">' + "".join(f"<div><b>{v}</b><span>{t}</span></div>" for v, t in items) + "</div>")


def show(fig, height, key, **layout):
    """Бүх графикт нэг загвар хэрэглээд зурна."""
    base = dict(height=height, margin=dict(l=8, r=12, t=12, b=8), plot_bgcolor="#fff", paper_bgcolor="#fff",
                font=dict(family=FONT, size=13, color=MUTED), showlegend=False, dragmode=False, separators=".,",
                hoverlabel=dict(bgcolor=INK, bordercolor=INK, font=dict(family=FONT, color="#fff", size=13)))
    fig.update_layout(**{**base, **layout})
    axis = dict(gridcolor=LINE, zeroline=False, automargin=True, ticks="outside", ticklen=7, tickcolor="#fff")
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    st.plotly_chart(fig, width="stretch", theme=None, key=key, config={"displayModeBar": False})
