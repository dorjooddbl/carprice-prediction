"""Аппын харагдах байдал: өдөр/шөнийн өнгө, хөдөлгөөн, зураг (тал, гэр, зам, машин), HTML бүрдлүүд.

Хэл, горим нь session_state.lang ("mn"/"en"), session_state.theme ("light"/"dark")-д байна.
Streamlit-ийн өөрийн горимыг кодоос сольж болдоггүй тул widget-ийн өнгийг CSS-ээр давхар тодорхойлно.
"""
from html import escape
from urllib.parse import quote

import streamlit as st

FONT = "Golos Text, sans-serif"
ORANGE, DEEP = "#ff8a1f", "#0b2e22"  # брэндийн улбар шар (машин, зам), гүн ногоон (дугаар, бичиг)
# brand/on: үндсэн товч, up/down: үнийг өсгөсөн/бууруулсан багана, good/fair/bad: хямд/зах зээлийн/үнэтэй
PALETTES = {
    "light": dict(bg="#eef6f1", panel="#ffffff", ink="#0b2e22", muted="#4b665b", line="#cfe2d8", field="#f0f7f3",
                  hover="#dff0e7", brand="#0c6b4a", on="#ffffff", brand2="#0f7f58", up="#0c6b4a", down="#ee6c1b", dot="#cbddd3",
                  good="#c9f2d3", good_t="#0a5a2c", fair="#e6ebe8", fair_t="#33473f", bad="#ffd9cf", bad_t="#8f2417",
                  sky1="#9cdcc0", sky2="#f6f6e4", far="#a3cdb8", mid="#4f9f7d", near="#1b7a57", road="#20302a", tip="#0b2e22", tip_t="#ffffff",
                  pitch="#0b2e22", lit="#ff8a1f", cloud=".95", stars="0", sun="26px", moon="-90px", beam="0", scheme="light"),
    "dark": dict(bg="#071c15", panel="#0f2b22", ink="#e9f7ef", muted="#a3c0b3", line="#25483b", field="#153529",
                 hover="#1c4435", brand="#45cf95", on="#06231a", brand2="#63dcab", up="#45cf95", down="#ff9a45", dot="#335648",
                 good="#14573a", good_t="#b6f5cd", fair="#22423a", fair_t="#d3e6dd", bad="#5c2418", bad_t="#ffcabd",
                 sky1="#052019", sky2="#1c6b51", far="#1a5a45", mid="#10452f", near="#0b3425", road="#14201b", tip="#e9f7ef", tip_t="#0b2e22",
                 pitch="#f1faf5", lit="#ffb35c", cloud=".13", stars="1", sun="-90px", moon="26px", beam="1", scheme="dark"),
}


def is_en():
    return st.session_state.get("lang") == "en"


def t(mn, en):
    """Идэвхтэй хэлний хувилбар."""
    return en if is_en() else mn


def pal():
    return PALETTES[st.session_state.get("theme", "dark")]


# Өгөгдөл дэх монгол утгуудын англи орчуулга
VALUES_EN = {
    "Бензин": "Petrol", "Газ": "Gas (LPG)", "Дизель": "Diesel", "Хайбрид": "Hybrid", "Цахилгаан": "Electric",
    "Автомат": "Automatic", "Механик": "Manual", "Буруу": "Right-hand drive", "Зөв": "Left-hand drive",
    "Бүх дугуй 4WD": "4WD", "Урдаа FWD": "FWD", "Хойноо RWD": "RWD",
    "Гэр бүлийн": "Family / wagon", "Жийп": "SUV", "Суудлын тэрэг": "Sedan",
    "00 гүйлттэй": "Zero mileage", "Дугаар аваагүй": "No plates yet", "Дугаар авсан": "Has plates",
    "Дугаартай нь зарна": "Sold with plates", "Тодорхойгүй": "Not stated",
    "ББСБ лизингтэй": "Non-bank leasing", "Банкны лизингтэй": "Bank leasing", "Лизинггүй": "No leasing",
    "Хувь лизингтэй": "Private leasing",
    "Улаанбаатар": "Ulaanbaatar", "Дархан-Уул": "Darkhan-Uul", "Дорноговь": "Dornogovi", "Орхон": "Orkhon",
    "Сэлэнгэ": "Selenge", "Сүхбаатар": "Sükhbaatar", "Хэнтий": "Khentii", "Өвөрхангай": "Övörkhangai",
    "Өмнөговь": "Ömnögovi", "Төв": "Töv", "Дундговь": "Dundgovi", "Дорнод": "Dornod",
    "Цагаан": "White", "Хар": "Black", "Саарал": "Grey", "Мөнгөлөг": "Silver", "Улаан": "Red", "Хөх": "Blue",
    "Цэнхэр": "Light blue", "Ногоон": "Green", "Шар": "Yellow", "Бор": "Brown", "Шаргал": "Beige", "Ягаан": "Pink",
    "Нил ягаан": "Purple", "Алтлаг": "Gold", "Улбар шар": "Orange", "Бусад": "Other", "Цагаан шар": "Cream",
    "Боронзон": "Bronze", "Сувдан цагаан": "Pearl white", "Хар саарал": "Dark grey", "Хүрэн": "Maroon", "Цайвар цэнхэр": "Pale blue",
}


def val(v):
    if is_en() and str(v).endswith("Бусад"):
        return "Other"
    return VALUES_EN.get(v, str(v).replace("-сери", " Series").replace("-класс", "-Class")) if is_en() else v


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


def svg(box, body, extra=""):
    return uri(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" {extra}>{body}</svg>')


def car_svg(kind, color):
    path, glass = BODIES[kind]
    wheel = ('<g class="w"><circle cx="{x}" cy="43" r="9.5" fill="#15191d"/><circle cx="{x}" cy="43" r="5" fill="#d5dce1"/>'
             '<path d="M{x} 38v10M{a} 43h10" stroke="#15191d" stroke-width="1.6"/></g>')
    return svg("0 0 120 54", '<style>.w{transform-box:fill-box;transform-origin:center;animation:s .45s linear 4}'
               '@keyframes s{to{transform:rotate(360deg)}}@media (prefers-reduced-motion:reduce){.w{animation:none}}</style>'
               f'<path d="{path}" fill="{color}"/><path d="{glass}" fill="#23323e"/>'
               '<path d="M6 35H115" stroke="#000" stroke-opacity=".14" stroke-width="2"/>'
               '<rect x="109" y="28" width="6" height="5" rx="2" fill="#fff6d0"/>'
               '<rect x="6" y="27" width="4" height="6" rx="1.5" fill="#d8392f"/>'
               + wheel.format(x=30, a=25) + wheel.format(x=91, a=86))


def hills_svg(c):
    return svg("0 0 1200 130",
               f'<path d="M0 74Q120 18 260 60Q400 6 560 58Q700 24 820 62Q980 2 1200 66V130H0Z" fill="{c["far"]}"/>'
               f'<path d="M0 92Q170 48 360 84T760 74T1200 88V130H0Z" fill="{c["mid"]}"/>'
               f'<path d="M0 110Q260 76 560 104T1200 98V130H0Z" fill="{c["near"]}"/>', 'preserveAspectRatio="none"')


def ger_svg(c):
    wall, shade = ("#ffffff", "#d9e3e8") if c["scheme"] == "light" else ("#8fa3b3", "#6f8596")
    return svg("0 0 96 62",
               f'<path d="M42 10H54L56 15H40Z" fill="{shade}"/><path d="M8 34Q26 15 48 13Q70 15 88 34Z" fill="{wall}"/>'
               f'<path d="M10 34H86V60H10Z" fill="{wall}"/><path d="M8 33H88V37H8Z" fill="#0c6b4a"/>'
               f'<path d="M10 49H86" stroke="{shade}" stroke-width="2"/>'
               f'<rect x="38" y="38" width="20" height="22" rx="1.5" fill="{c["lit"]}"/>'
               f'<path d="M48 38V60M38 49H58" stroke="{shade}" stroke-width="1.5"/>')


CLOUD = svg("0 0 120 44", '<path d="M22 40a12 12 0 0 1 0-24 18 18 0 0 1 34-6 14 14 0 0 1 24 8 11 11 0 0 1 8 22Z" fill="#fff"/>')
STARS = svg("0 0 400 130", "".join(
    f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff"/>' for x, y, r in
    [(22, 18, 1.2), (58, 52, .8), (97, 12, .9), (131, 38, 1.3), (168, 70, .8), (196, 20, 1), (233, 48, .8), (262, 14, 1.4),
     (301, 34, .9), (338, 60, 1.1), (366, 16, .8), (388, 44, 1.2), (75, 88, .8), (285, 82, .9), (148, 8, .7), (320, 8, .8)]))


def meander(color):
    """Алхан хээ: давтагдах нэг хэсэг."""
    return svg("0 0 24 12", f'<path d="M0 10.5H22V2H8V6.5H15M22 10.5H24" fill="none" stroke="{color}" stroke-width="1.8"/>')


BASE_CSS = """
@property --v {syntax: "<integer>"; inherits: false; initial-value: 0;}
.stApp {background: var(--bg); color: var(--ink); color-scheme: var(--scheme); transition: background-color .7s, color .4s;}
header[data-testid="stHeader"] {background: transparent;}
.block-container {padding: 1.2rem 1.5rem 4rem; max-width: 1120px;}
div[data-testid="stMarkdownContainer"] {margin-bottom: 0 !important;}
h2 {font-size: 1.75rem !important; font-weight: 750 !important; letter-spacing: -.02em; line-height: 1.2 !important; padding: 0 !important;}
h3 {font-size: 1.2rem !important; font-weight: 700 !important; padding: 0 !important;}

/* --- Streamlit widget-ийн өнгийг хоёр горимд --- */
.stApp h2, .stApp h3, .stApp label p, .stApp li, .stApp summary, .stApp summary p, .stApp td, .stApp th,
.stApp div[data-testid="stSliderThumbValue"], .stApp div[data-testid="stMarkdownContainer"] {color: var(--ink) !important;}
div[data-testid="stWidgetLabel"] p {font-size: 1.02rem; font-weight: 550;}
.react-aria-ComboBox > div[role="group"], div[data-testid="stTextInputRootElement"], div[data-testid="stTextInputRootElement"] > div,
div[data-testid="stNumberInputContainer"], div[data-testid="stNumberInputContainer"] > div, div[data-testid="stTextArea"] textarea, div[data-testid="stTextAreaRootElement"]
  {background-color: var(--field) !important; border-color: var(--line) !important; color: var(--ink) !important;}
.react-aria-ComboBox > div[role="group"], div[data-testid="stTextInputRootElement"], div[data-testid="stNumberInputContainer"] {min-height: 50px; border-radius: 12px;}
.stApp input {color: var(--ink) !important; background: transparent !important;}
.stApp input::placeholder, .stApp textarea::placeholder {color: var(--muted) !important; opacity: 1;}
.react-aria-ComboBox button, div[data-testid="stNumberInputContainer"] button {background: transparent !important; color: var(--ink) !important;}
body :has(> [role="listbox"]), body [role="listbox"], .react-aria-Popover {background: var(--panel) !important; border-color: var(--line) !important; color: var(--ink) !important;}
body [role="option"], body [role="option"] * {color: var(--ink) !important;}
body [role="option"] {background: transparent !important;}
body [role="option"][data-focused], body [role="option"]:hover, body [role="option"][aria-selected="true"] {background: var(--hover) !important;}
div[role="tablist"] {gap: 6px;}
div[role="tab"] {min-height: 48px; padding: 0 12px; border-radius: 10px 10px 0 0; transition: background-color .2s;}
div[role="tab"]:hover {background: var(--hover);}
.stApp div[role="tab"] p {font-size: 1.05rem !important; font-weight: 600; color: var(--muted) !important;}
.stApp div[role="tab"][aria-selected="true"] p {color: var(--ink) !important;}
div[data-testid="stExpander"] details {background: var(--panel); border-color: var(--line); border-radius: 14px;}
div[data-testid="stExpander"] summary {background: transparent !important;}
.stApp [data-testid^="stTooltip"] svg, .stApp label svg {stroke: var(--muted) !important; color: var(--muted) !important;}
div[data-testid="stExpander"] summary:hover {background: var(--hover) !important; border-radius: 14px;}
.stButton button, .stFormSubmitButton button {min-height: 48px; border-radius: 12px; font-weight: 600; background: var(--panel);
  color: var(--ink); border-color: var(--line); transition: transform .15s, background-color .2s, border-color .2s;}
.stButton button:hover, .stFormSubmitButton button:hover {transform: translateY(-2px); border-color: var(--brand); color: var(--ink);}
.stButton button:active, .stFormSubmitButton button:active {transform: translateY(1px) scale(.98);}
.stApp button:focus-visible {outline: 3px solid var(--brand) !important; outline-offset: 2px;}
button[kind="primary"], button[kind="primaryFormSubmit"] {background: var(--brand) !important; border-color: var(--brand) !important; color: var(--on) !important;}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover {background: var(--brand2) !important;}
button[kind="primary"] p, button[kind="primaryFormSubmit"] p {font-size: 1.1rem; font-weight: 700; color: var(--on) !important;}
button[data-variant="segmented_control"] {background: var(--field) !important; border-color: var(--line) !important; min-height: 44px; transition: background-color .25s;}
button[data-variant="segmented_control"] p {color: var(--ink) !important;}
button[data-variant="segmented_control"][data-selected="true"] {background: var(--brand) !important; border-color: var(--brand) !important;}
button[data-variant="segmented_control"][data-selected="true"] p {color: var(--on) !important; font-weight: 650;}
.stApp table {width: 100%; font-size: .92rem;} .stApp td, .stApp th {border-color: var(--line) !important;}

/* --- Толгой --- */
.brand {font-size: 1.08rem; font-weight: 700; display: flex; align-items: center; gap: 10px; line-height: 1.2;}
.brand b {display: block; font-size: 1.5rem; font-weight: 850; letter-spacing: -.03em; line-height: 1;}
.brand small {display: block; font-size: .84rem; font-weight: 500; color: var(--muted); margin-top: 3px;}
.brand i {flex: none; width: 46px; height: 46px; background: url("app/static/icon.png") center/cover;}
.pattern {height: 12px; background: var(--meander) 0 0/24px 12px repeat-x; opacity: .75;}
.st-key-top button {min-height: 40px; padding: 0 14px;}
.note {color: var(--muted); font-size: 1rem; line-height: 1.5; max-width: 68ch; margin: 0;}
.foot {color: var(--muted); font-size: .85rem; line-height: 1.55; max-width: 90ch; padding-top: 1rem;}

div[class*="st-key-panel_"] {background: var(--panel); border-radius: 18px; padding: 24px 26px; animation: rise .45s ease-out both; transition: background-color .7s;}

/* Алхам: жижиг машин замаар урагшилна */
.steps {display: flex; gap: 16px; align-items: center; color: var(--muted); font-size: .95rem;}
.steps .lane {box-shadow: 0 0 0 1.5px var(--line); position: relative; flex: none; width: 170px; height: 12px; border-radius: 6px;
  background: repeating-linear-gradient(90deg, #ff8a1f 0 9px, transparent 9px 17px) 6px 5px/100% 2px no-repeat, var(--road);}
.steps .lane i {position: absolute; width: 40px; height: 18px; bottom: 5px; background: center/contain no-repeat; left: calc(var(--p) * 1px); animation: hop .8s cubic-bezier(.3,.8,.3,1) both;}
@keyframes hop {from {left: calc(var(--from) * 1px);}}

/* --- Тал --- */
.scene {position: relative; overflow: hidden; border-radius: 18px; animation: rise .45s ease-out both;}
.sky {position: relative; height: 190px; overflow: hidden; background: linear-gradient(var(--sky1), var(--sky2));}
.sky.low .sun, .sky.low .moon {scale: .62; translate: 0 -16px;}
.sky.tall {height: 250px;} .sky.low {height: 104px;}
.sky i {position: absolute; display: block;}
.sky .hills {left: 0; right: 0; bottom: 0; height: 92px; background: var(--hills) 0 100%/100% 100% no-repeat;}
.sky .ger {width: 78px; height: 50px; bottom: 9px; left: 9%; background: var(--ger) center/contain no-repeat;}
.sky .smoke {width: 9px; height: 9px; border-radius: 50%; background: #fff; opacity: 0; bottom: 52px; left: calc(9% + 35px); animation: smoke 5s ease-out infinite;}
.sky .smoke.b {animation-delay: 2.5s;}
@keyframes smoke {0% {opacity: 0; transform: none;} 20% {opacity: .5;} 100% {opacity: 0; transform: translate(20px, -52px) scale(2.6);}}
.sky .sun, .sky .moon {width: 52px; height: 52px; border-radius: 50%; right: 7%; transition: top 1.1s cubic-bezier(.3,1.2,.5,1);}
.sky .sun {top: var(--sun); background: #ffb347; box-shadow: 0 0 0 11px #ffb34744;}
.sky .moon {top: var(--moon); background: transparent; box-shadow: inset -13px -7px 0 0 #f5efd2; transform: rotate(-12deg);}
.sky .stars {inset: 0 0 40px; background: var(--starry) 0 0/400px 130px; opacity: var(--stars); transition: opacity 1s; animation: twinkle 4s ease-in-out infinite alternate;}
@keyframes twinkle {from {filter: brightness(1);} to {filter: brightness(.55);}}
.sky .cloud {width: 104px; height: 38px; top: 30px; left: 62%; background: var(--puff) center/contain no-repeat; opacity: var(--cloud); animation: drift 38s ease-in-out infinite alternate;}
.sky .cloud.b {width: 70px; height: 26px; top: 64px; left: 34%; animation-duration: 52s; animation-direction: alternate-reverse;}
.sky.tall .cloud {top: 98px;} .sky.tall .cloud.b {top: 122px;}
@keyframes drift {from {transform: translateX(-60px);} to {transform: translateX(90px);}}
.road {position: relative; height: 62px; background: var(--road); transition: background-color .7s;}
.road::after {content: ""; position: absolute; left: 0; right: 0; bottom: 14px; height: 5px;
  background: repeating-linear-gradient(90deg, #ff8a1f 0 34px, transparent 34px 60px); animation: roll 1.7s cubic-bezier(.2,.8,.25,1) both;}
@keyframes roll {from {background-position-x: 720px;}}
.car {position: absolute; z-index: 3; width: 124px; height: 56px; bottom: 26px; background: center/contain no-repeat;
  left: clamp(56px, calc(var(--p) * 1%), calc(100% - 64px)); transform: translateX(-50%); transition: left .9s cubic-bezier(.3,.9,.3,1);
  animation: drive 1.7s cubic-bezier(.2,.8,.25,1) both, bump .28s ease-in-out 6;}
@keyframes drive {from {left: -20%;}}
@keyframes bump {50% {translate: 0 -2px;}}
.car::before {content: ""; position: absolute; left: -16px; bottom: 4px; width: 16px; height: 16px; border-radius: 50%; background: #cfc3a4; opacity: 0;
  box-shadow: -14px -4px 0 -3px #cfc3a4, -27px 2px 0 -5px #cfc3a4; animation: dust 1.7s ease-out both;}
@keyframes dust {0% {opacity: .85;} 70% {opacity: .5;} 100% {opacity: 0; transform: translateX(-26px) scale(1.5);}}
.car::after {content: ""; position: absolute; left: 95%; top: 34%; width: 110px; height: 46px; opacity: var(--beam); transition: opacity .8s .3s;
  background: linear-gradient(90deg, #fff0a8aa, transparent); clip-path: polygon(0 34%, 100% 0, 100% 100%, 0 56%);}
@keyframes rise {from {opacity: 0; transform: translateY(12px);}}
.say::after {content: ""; position: absolute; top: 100%; left: calc(var(--p) * 1%); width: 2px; height: 38px; background: var(--tip);}
.lap .say::after {display: none;}
.say {position: absolute; z-index: 4; bottom: 124px; left: calc(var(--p) * 1%); transform: translateX(calc(var(--p) * -1%));
  background: var(--tip); color: var(--tip_t); border-radius: 10px; padding: 6px 13px; font-weight: 600; white-space: nowrap; font-size: .98rem;
  transition: left .9s cubic-bezier(.3,.9,.3,1), transform .9s cubic-bezier(.3,.9,.3,1); animation: rise .4s 1.1s ease-out both;}
.lap {height: 104px; border-top: 2px solid #ffffff22;}
.lap .say {bottom: 66px; background: none; color: #fff; padding: 0; left: 18px; transform: none;}
.zones {display: grid; grid-template-columns: 27fr 46fr 27fr; text-align: center; font-weight: 700; line-height: 1.3;}
.zones div {padding: 12px 6px; font-size: 1rem;}
.zones span {display: block; font-weight: 450; font-size: .88rem;}
.good {background: var(--good); color: var(--good_t);} .fair {background: var(--fair); color: var(--fair_t);} .bad {background: var(--bad); color: var(--bad_t);}
.pitch {position: absolute; z-index: 2; top: 26px; left: 30px; right: 110px; color: var(--pitch);}
.pitch b {display: block; font-size: clamp(1.6rem, 4.4vw, 2.6rem); font-weight: 800; letter-spacing: -.03em; line-height: 1.1;}
.pitch span {display: block; font-size: 1.08rem; margin-top: 8px;}

/* --- Үнэ: машины улсын дугаар шиг --- */
.price .what {color: var(--muted); font-size: 1.05rem;}
.plate {position: relative; display: inline-flex; align-items: center; gap: 20px; margin: 12px 0 14px; padding: 12px 34px 12px 30px; background: #fff; color: #0b2e22;
  border-radius: 14px; border: 4px solid #0b2e22; outline: 3px solid #fff; transform-origin: 14px 14px; animation: hang .9s cubic-bezier(.3,1.5,.5,1) both; max-width: 100%;}
.plate {box-shadow: 0 0 0 4px var(--line);}
.plate::before, .plate::after {content: ""; position: absolute; top: 50%; width: 9px; height: 9px; margin-top: -4.5px; border-radius: 50%; background: #9aa8b1;}
.plate::before {left: 9px;} .plate::after {right: 9px;}
@keyframes hang {0% {opacity: 0; transform: rotate(-9deg) translateY(-14px);} 55% {opacity: 1; transform: rotate(2.5deg);} 100% {transform: none;}}
.plate i {flex: none; width: 46px; height: 46px; background: url("app/static/icon.png") center/cover;}
.plate .num {font-size: clamp(2.6rem, 8vw, 4.5rem); font-weight: 800; letter-spacing: -.03em; line-height: 1; white-space: nowrap;}
.plate .n {--v: var(--to); counter-reset: v var(--v); transition: --v .8s ease-out; animation: count 1.1s ease-out;}
.plate .n::before {content: counter(v);}
@keyframes count {from {--v: 0;}}
.plate small {font-size: .4em; font-weight: 700; letter-spacing: 0; margin-left: .3em;}
.price p b {white-space: nowrap;}
.price p {margin: 0; font-size: 1.1rem; line-height: 1.5;}
.trust {display: flex; gap: 12px; align-items: baseline; line-height: 1.45; margin-top: 12px; color: var(--muted); font-size: .95rem;}
.trust em {display: flex; gap: 4px;}
.trust em i {width: 11px; height: 11px; border-radius: 50%; background: var(--dot);} .trust em i.on {background: #35a34a;}
.trust.mid em i.on {background: #dd9a00;} .trust.low em i.on {background: #dc4a38;}

/* Дүгнэлт: тамга */
.verdict {border-radius: 16px; padding: 18px 22px; font-size: 1.05rem; line-height: 1.5; display: flex; flex-wrap: wrap; gap: 14px 24px; align-items: center; animation: rise .4s ease-out both;}
.verdict span {flex: 1 1 260px;}
.stamp {flex: none; border: 3px solid currentColor; box-shadow: inset 0 0 0 2px var(--mat), inset 0 0 0 3.5px currentColor; border-radius: 10px; padding: 9px 18px; font-size: 1.3rem; font-weight: 800;
  text-transform: uppercase; letter-spacing: .02em; rotate: -4deg; animation: stamp .5s .9s cubic-bezier(.2,1.4,.4,1) both;}
.good {--mat: var(--good);} .fair {--mat: var(--fair);} .bad {--mat: var(--bad);}
@keyframes stamp {from {opacity: 0; scale: 2.3; rotate: 9deg;}}

/* Логоны салаа зам: зүүн = авах, баруун = болгоомжлох. Дүгнэлтэд тохирох салаа нь асна */
.fork {flex: none; width: 52px; height: 62px; fill: none; stroke-width: 11; stroke-linejoin: round;}
.fork .off {stroke: currentColor; opacity: .22;}
.fork .on {stroke: var(--lit-road); stroke-dasharray: 72; animation: light .7s .35s ease-out both;}
.good {--lit-road: #18b35f;} .fair {--lit-road: #ff8a1f;} .bad {--lit-road: #e2442f;}
@keyframes light {from {stroke-dashoffset: 72;} to {stroke-dashoffset: 0;}}

/* Нөлөөллийн мөрүүд */
.why {display: grid; gap: 13px;}
.why .row {display: grid; grid-template-columns: minmax(130px, 1.1fr) 2fr 92px; gap: 14px; align-items: center;}
.why .row span {color: var(--muted); font-size: .9rem; display: block;}
.why .bar {height: 16px; background: var(--field); border-radius: 8px; overflow: hidden;}
.why .bar i {display: block; height: 100%; border-radius: 8px; width: calc(var(--w) * 1%); transition: width .6s; animation: grow .9s ease-out both;}
@keyframes grow {from {width: 0;}}
.why .up i {background: var(--up);} .why .down i {background: var(--down);}
.why .val {font-weight: 700; text-align: right; white-space: nowrap;}

/* Зарын карт */
.ads {display: grid; grid-template-columns: repeat(auto-fill, minmax(225px, 1fr)); gap: 14px;}
.ads a {display: block; background: var(--panel); border: 1px solid var(--line); border-radius: 14px; padding: 15px 17px; color: var(--ink) !important;
  text-decoration: none !important; transition: transform .18s, border-color .18s, background-color .7s;}
.ads a:hover {transform: translateY(-3px); border-color: var(--brand);}
.ads a:focus-visible {outline: 3px solid var(--brand); outline-offset: 2px;}
.ads b {display: block; font-size: 1.35rem; font-weight: 750; letter-spacing: -.02em;}
.ads .t {font-weight: 600;} .ads .m {color: var(--muted); font-size: .92rem;}
.ads .tag {display: inline-block; margin: 9px 0 0; padding: 3px 10px; border-radius: 7px; font-size: .88rem; font-weight: 600;}

.stats {display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 18px 28px;}
.stats b {display: block; font-size: 1.9rem; font-weight: 750; letter-spacing: -.02em;}
.stats span {color: var(--muted); line-height: 1.4; display: block;}

@media (max-width: 640px) {
  .block-container {padding: 1rem .8rem 3rem;}
  div[class*="st-key-panel_"] {padding: 18px 16px; border-radius: 16px;}
  .brand small {font-size: .76rem;} .st-key-top {flex-wrap: nowrap !important; gap: 8px !important;} .st-key-prefs {flex: none !important; flex-wrap: nowrap !important; gap: 8px !important;} .st-key-top > div:first-child {flex: 1 1 0 !important; min-width: 0 !important;}
  .steps .lane {width: 120px;} .steps .lane i {left: calc(var(--p) * .7px);}
  .pitch {left: 18px; right: 84px; top: 20px;} .pitch span {font-size: 1rem;}
  .sky.tall .cloud, .sky.tall .cloud.b {display: none;}
  .car {width: 96px; height: 44px;} .say {bottom: 122px;} .say::after {height: 50px;} .lap .say {bottom: 66px;} .car::after {width: 74px; height: 36px;}
  .plate {gap: 12px; padding: 10px 26px;} .plate i {width: 34px; height: 34px;}
  .zones div {font-size: .88rem; padding: 10px 4px;} .zones span {font-size: .8rem;}
  div[role="tablist"] {gap: 0; width: 100%;} div[role="tab"] {flex: 1 1 auto; justify-content: center; padding: 0 4px;}
  .stApp div[role="tab"] p {font-size: .97rem !important;}
  .st-key-popular {display: grid !important; grid-template-columns: 1fr 1fr; gap: 10px !important;}
  .st-key-popular > div, .st-key-popular button {width: 100% !important;} .st-key-popular button {height: 100%; min-height: 56px; white-space: normal;}
  .st-key-popular button [data-testid="stMarkdownContainer"], .st-key-popular button p {white-space: normal !important; line-height: 1.25;}
  .st-key-nav div[data-testid="stHorizontalBlock"] {flex-direction: column-reverse; align-items: stretch;}
  .st-key-nav div[data-testid="stColumn"] {width: 100% !important; min-width: 100% !important; flex: none !important;}
  .st-key-share, .st-key-share > div {width: 100% !important;}
  .why .row {grid-template-columns: 1fr auto; gap: 5px 10px;} .why .bar {grid-column: 1 / -1; grid-row: 2;}
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {animation: none !important; transition: none !important;}
}
"""


def css():
    c = pal()
    roots = "".join(f"--{k}: {v}; " for k, v in c.items())
    cars = "".join(f".car.{k}.{n}, .steps .lane i.{k}.{n} {{background-image: {car_svg(k, col)};}}\n"
                   for k in BODIES for n, col in (("one", ORANGE), ("two", "#f4f9f6")))
    # Фонт апптай хамт байгаа тул интернэтгүй ажиллана; ₮ тэмдэгт системийн фонтоор гарна
    return (f'<style>@font-face {{font-family: "Golos Text"; src: url("app/static/GolosText.ttf") format("truetype"); '
            f'font-weight: 400 900; font-display: swap;}}\n:root {{{roots}--hills: {hills_svg(c)}; --ger: {ger_svg(c)}; '
            f'--puff: {CLOUD}; --starry: {STARS}; --meander: {meander(c["brand"])};}}\n{cars}{BASE_CSS}</style>')


# ---------------------------------------------------------------- HTML бүрдлүүд
def html(body):
    """Мөрийн эхний зайг арилгана, эс бөгөөс markdown кодын блок гэж ойлгоно."""
    st.markdown(body if body.startswith("<style>") else "".join(ln.strip() + " " for ln in body.splitlines()),
                unsafe_allow_html=True)


def number(x):
    """Хүн уншихад амар: 25.3 сая, харин 100 саяас дээш бол бүхлээр."""
    m = x / 1e6
    return f"{m:,.0f}" if m >= 100 else f"{m:,.1f}"


def mil(x):
    return t(f"{number(x)} сая ₮", f"₮{number(x)}M")


def span(r):
    lo, hi = number(r["low"]), number(r["high"])
    return t(f"{lo}–{hi} сая ₮", f"₮{lo}–{hi}M")


def note(text):
    html(f'<p class="note">{text}</p>')


def panel(key):
    return st.container(key=f"panel_{key}")


def sky(size="", ger=True):
    home = '<i class="ger"></i><i class="smoke"></i><i class="smoke b"></i>' if ger else ""
    return (f'<div class="sky {size}"><i class="stars"></i><i class="sun"></i><i class="moon"></i>'
            f'<i class="cloud"></i><i class="cloud b"></i><i class="hills"></i>{home}</div>')


def steps(now, kind="family"):
    names = [t("Машинаа сонгох", "Choose the car"), t("Он, гүйлт", "Year and mileage")]
    at = [4, 66]
    html(f'<div class="steps"><div class="lane"><i class="{kind} one" style="--p: {at[now]}; --from: {at[max(now - 1, 0)]}"></i></div>'
         f'<span>{t(f"{now + 1}-р алхам", f"Step {now + 1} of 2")}: {names[now]}</span></div>')


def welcome():
    html(f"""<div class="scene">{sky("tall")}<div class="road"><div class="car family one" style="--p: 72"></div></div>
    <div class="pitch"><b>{t("Энэ машин хэдэн төгрөгийн үнэтэй вэ?", "What is this car really worth?")}</b>
    <span>{t("Хоёр асуултад хариулаад зах зээлийн үнийг нь мэдээрэй.",
             "Answer two questions and get its market price in Mongolia.")}</span></div></div>""")


def kind_of(car):
    return BODY_KIND.get(car.get("body"), "sedan")


def judge(ask, r):
    """Зарын үнийг хүрээтэй харьцуулах → css анги."""
    return "good" if ask < r["low"] else "bad" if ask > r["high"] else "fair"


def price_road(car, r, ask):
    """Машин замын аль хэсэгт зогссоноор үнэ хямд, үнэтэйг харуулна.
    Зах зээлийн хүрээ үргэлж замын 27–73%-д байна."""
    v = ask or r["price"]
    p = max(9, min(91, 27 + (v - r["low"]) / (r["high"] - r["low"]) * 46))
    label = t("Зарын үнэ", "Asking price") if ask else t("Таны машин", "Your car")
    lo, hi = mil(r["low"]), mil(r["high"])
    html(f"""<div class="scene">{sky()}<div class="road"><div class="car {kind_of(car)} one" style="--p: {p:.1f}"></div>
    <div class="say" style="--p: {p:.1f}">{label} {mil(v)}</div></div>
    <div class="zones"><div class="good">{t("Хямд", "Cheap")}<span>{t(f"{lo}-с доош", f"below {lo}")}</span></div>
    <div class="fair">{t("Зах зээлийн үнэ", "Market price")}<span>{span(r)}</span></div>
    <div class="bad">{t("Үнэтэй", "Expensive")}<span>{t(f"{hi}-с дээш", f"above {hi}")}</span></div></div></div>""")


def price_text(title, r, rel):
    whole, tenth = divmod(round(r["price"] / 1e5), 10)
    kind, dots, trust = {
        "Өндөр": ("", 3, t("Найдвартай таамаглал", "Reliable estimate")),
        "Дунд": ("mid", 2, t("Дунд зэргийн найдвартай", "Fairly reliable")),
        "Бага": ("low", 1, t("Найдвар багатай, зөвхөн баримжаа болгоорой", "Low reliability, treat as a rough guide")),
    }[rel["level"]]
    if rel["n"]:
        basis = t(f"ижил загварын {rel['n']} зартай харьцуулсан, ердийн алдаа {rel['median_ape']:.0f}% орчим",
                  f"compared with {rel['n']} {'ad' if rel['n'] == 1 else 'ads'} for this model, typical error about {rel['median_ape']:.0f}%")
    else:
        basis = t("ижил загварын зар олдоогүй", "no ads found for this model")
    dot = "".join(f'<i class="{"on" if i < dots else ""}"></i>' for i in range(3))
    line = t(f"Ийм машиныг ихэвчлэн <b>{span(r)}</b>-ийн хооронд зарж байна.", f"Cars like this are usually listed at <b>{span(r)}</b>.")
    html(f"""<div class="price"><div class="what">{escape(title)}</div>
    <div class="plate" role="img" aria-label="{mil(r['price'])}"><i></i><div class="num"><span class="n" style="--to: {whole}"></span>.{tenth}<small>{t("сая ₮", "million ₮")}</small></div></div>
    <p>{line}</p><div class="trust {kind}"><em>{dot}</em><span>{trust}: {basis}.</span></div></div>""")


def verdict(ask, r):
    kind = judge(ask, r)
    word = {"good": t("Хямд байна", "Good price"), "fair": t("Боломжийн", "Fair price"), "bad": t("Үнэтэй байна", "Overpriced")}[kind]
    diff = ask - r["price"]
    if abs(diff) / r["price"] < .02:
        body = t("Бидний тооцсон үнэтэй бараг ижил.", "Almost exactly our estimate.")
    else:
        body = t(f"Бидний тооцсон үнээс {mil(abs(diff))}-өөр {'өндөр' if diff > 0 else 'бага'}.",
                 f"{mil(abs(diff))} {'above' if diff > 0 else 'below'} our estimate.")
    tip = {"good": t("Яагаад хямд байгааг асууж, машиныг биечлэн сайн үзээрэй.",
                     "Ask why it is cheap and inspect the car in person."),
           "fair": t("Зах зээлийн ердийн хүрээнд багтаж байна.", "It is within the usual market range."),
           "bad": t("Үнэ тохирч үзэх эсвэл доорх төстэй заруудтай харьцуулаарай.",
                    "Try negotiating, or compare it with the similar ads below.")}[kind]
    left, right = "M30 68V34L12 8", "M30 68V34L48 8"
    lit = {"good": [left], "bad": [right], "fair": [left, right]}[kind]
    fork = "".join(f'<path class="off" d="{d}"/>' for d in (left, right) if d not in lit) + "".join(f'<path class="on" d="{d}"/>' for d in lit)
    html(f'<div class="verdict {kind}"><svg class="fork" viewBox="0 0 60 70" aria-hidden="true">{fork}</svg><b class="stamp">{word}</b><span>{body} {tip}</span></div>')


SHARE_JS = """
export default function ({parentElement, data}) {
  const btn = parentElement.querySelector("button"), out = parentElement.querySelector("input"), say = parentElement.querySelector("span");
  btn.textContent = data.label; out.value = data.url; out.setAttribute("aria-label", data.label);
  out.hidden = true; say.textContent = "";
  const done = () => { say.textContent = data.done; clearTimeout(btn.timer); btn.timer = setTimeout(() => { say.textContent = ""; }, 4000); };
  btn.onclick = async () => {
    if (navigator.share && matchMedia("(pointer: coarse)").matches) {
      try { await navigator.share({title: data.text, text: data.text, url: data.url}); return; }
      catch (e) { if (e.name === "AbortError") return; }
    }
    try { await navigator.clipboard.writeText(data.url); done(); }
    catch (e) { out.hidden = false; out.select(); say.textContent = data.manual; }
  };
}
"""
SHARE_CSS = """
:host {display: block; width: 100%;}
div {width: 100%; display: flex; flex-wrap: wrap; align-items: center; gap: 10px 14px; font-family: "Golos Text", sans-serif;}
button {min-height: 48px; padding: 0 22px; border-radius: 12px; border: 1px solid var(--line); background: var(--panel); color: var(--ink);
  font: 600 1rem "Golos Text", sans-serif; cursor: pointer; transition: transform .15s, border-color .2s;}
button:hover {transform: translateY(-2px); border-color: var(--brand);} button:active {transform: scale(.98);}
button:focus-visible {outline: 3px solid var(--brand); outline-offset: 2px;}
span {color: var(--muted); font-size: .95rem;}
input {flex: 1 1 100%; min-width: 0; min-height: 44px; padding: 0 12px; border-radius: 10px; border: 1px solid var(--line); background: var(--field); color: var(--ink);}
input[hidden] {display: none;}
@media (max-width: 640px) {button {width: 100%;}}
@media (prefers-reduced-motion: reduce) {button {transition: none;}}
"""


def share(url, text):
    """Утсан дээр системийн хуваалцах цэс, компьютерт холбоос хуулна."""
    part = st.components.v2.component("share_result", html="<div><button type='button'></button><span role='status'></span><input readonly hidden></div>",
                                      css=SHARE_CSS, js=SHARE_JS)
    part(key="share", data={"url": url, "text": text, "label": t("Үр дүнг хуваалцах", "Share this result"),
                            "done": t("Холбоос хуулагдлаа", "Link copied"),
                            "manual": t("Доорх холбоосыг хуулаарай", "Copy the link below")})


def reasons(rows):
    """rows: [(нэр, тайлбар, ₮)] → өсгөсөн / бууруулсан мөрүүд."""
    top = max([abs(v) for *_, v in rows] + [1])
    out = ""
    for name, detail, v in rows:
        sub = f"<span>{escape(detail)}</span>" if detail else ""
        amount = f"{abs(v) / 1e6:,.1f}"
        out += (f'<div class="row"><div>{escape(name)}{sub}</div><div class="bar {"up" if v >= 0 else "down"}">'
                f'<i style="--w: {max(abs(v) / top * 100, 2):.0f}"></i></div>'
                f'<div class="val">{"+" if v >= 0 else "−"}{t(f"{amount} сая", f"₮{amount}M")}</div></div>')
    html(f'<div class="why">{out}</div>')


def ads(D):
    """Зарын картууд. Карт бүхэлдээ unegui.mn рүү холбоостой."""
    out = ""
    for x in D.itertuples():
        gap = abs((x.price - x.pred) / x.pred * 100)
        kind = judge(x.price, {"low": x.low, "high": x.high})
        tag = {"good": t(f"Тооцсон үнээс {gap:.0f}% хямд", f"{gap:.0f}% below estimate"),
               "bad": t(f"Тооцсон үнээс {gap:.0f}% үнэтэй", f"{gap:.0f}% above estimate"),
               "fair": t("Зах зээлийн үнэд", "Market price")}[kind]
        km = t("гүйлт тодорхойгүй", "mileage unknown") if x.mileage != x.mileage else f"{x.mileage:,.0f} {t('км', 'km')}"
        out += (f'<a href="{escape(x.url)}" target="_blank" rel="noopener"><b>{mil(x.price)}</b>'
                f'<div class="t">{escape(x.brand)} {escape(val(x.model))}</div><div class="m">{x.year}{t(" он", "")}, {km}</div>'
                f'<div class="tag {kind}">{tag}</div></a>')
    html(f'<div class="ads">{out}</div>')


def race(cars):
    """Хоёр машин үнийнхээ хэмжээгээр урагшилна. cars: [(car, нэр, үнэ)]"""
    top = max(p for *_, p in cars)
    laps = "".join(f'<div class="road lap"><div class="car {kind_of(c)} {n}" style="--p: {14 + p / top * 74:.1f}"></div>'
                   f'<div class="say">{escape(name)}: {mil(p)}</div></div>' for (c, name, p), n in zip(cars, ("one", "two")))
    html(f'<div class="scene">{sky("low")}{laps}</div>')


def stats(items):
    html('<div class="stats">' + "".join(f"<div><b>{v}</b><span>{x}</span></div>" for v, x in items) + "</div>")


def show(fig, height, key, **layout):
    """Бүх графикт нэг загвар хэрэглээд зурна."""
    c = pal()
    base = dict(height=height, margin=dict(l=8, r=12, t=12, b=8), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family=FONT, size=13, color=c["muted"]), showlegend=False, dragmode=False, separators=".,",
                hoverlabel=dict(bgcolor=DEEP, bordercolor=DEEP, font=dict(family=FONT, color="#fff", size=13)))
    fig.update_layout(**{**base, **layout})
    axis = dict(gridcolor=c["line"], zeroline=False, automargin=True, ticks="outside", ticklen=7, tickcolor="rgba(0,0,0,0)")
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    st.plotly_chart(fig, width="stretch", theme=None, key=key, config={"displayModeBar": False})
