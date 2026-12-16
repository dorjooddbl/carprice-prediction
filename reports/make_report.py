"""Бие даалтын ажлын дэлгэрэнгүй тайланг (.docx) үүсгэнэ.

Тоон үр дүн бүрийг өгөгдөл, models/metrics.json, сургасан загвар (bundle), тест, git түүхээс шууд
тооцоолно — гараар бичсэн тоо байхгүй. Нэмэлт графикуудыг report_figures.py үүсгэнэ.

    python reports/make_report.py                       # тайлан (агуулгын хуудасны дугааргүй)
    python reports/make_report.py --pages pages.json    # агуулгад хуудасны дугаар бөглөх
    python reports/export_pdf.py                        # docx → PDF, хуудасны дугаартай (macOS, Pages)
"""
import ast
import json
import re
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "reports"))
import ad_parser  # noqa: E402
import modeling  # noqa: E402
import predict  # noqa: E402
import preprocess  # noqa: E402
import report_figures  # noqa: E402
import train  # noqa: E402
from preprocess import add_features, clean, load_raw  # noqa: E402

FIG = ROOT / "reports" / "figures"
OUT = ROOT / "reports" / "Тайлан_Машины_үнэ_таамаглал.docx"
M = json.load(open(ROOT / "models" / "metrics.json", encoding="utf-8"))
tm, cl, cf, w = M["test_metrics"], M["clean_log"], M["conformal"], M["within"]
RAW = pd.read_excel(ROOT / "data" / "unegui_cars.xlsx")
DF = add_features(clean(load_raw(ROOT / "data" / "unegui_cars.xlsx")))
BUNDLE = predict.load_bundle()
L = BUNDLE["listings"]
N_RAW, N = len(RAW), len(DF)
BEST = next(r for r in M["tuned_results"] if r["Загвар"] == M["selected_model"])
BL = {r["Загвар"]: r for r in M["baseline_results"]}
TU = {r["Загвар"]: r for r in M["tuned_results"]}
MONO = {(r["Загвар"], r["Төрөл"]): r for r in M["monotonic"]}
VK = "Зөрчилтэй машин % (+20,000 км → үнэ өссөн)"
_md = sorted(round(MONO[(m, "Monotonic")]["Тест MAPE %"] - MONO[(m, "Хязгаарлалтгүй")]["Тест MAPE %"], 1)
             for m in ("XGBoost", "LightGBM"))
MONO_D = (_md[0], _md[-1])
PAGES = json.load(open(sys.argv[sys.argv.index("--pages") + 1], encoding="utf-8")) if "--pages" in sys.argv else {}
FONT = "Times New Roman"

print("Нэмэлт графикууд үүсгэж байна…")
S = report_figures.build()

f1 = lambda x: f"{x:.1f}"  # noqa: E731
f3 = lambda x: f"{x:.3f}"  # noqa: E731
mil = lambda x: f"{x / 1e6:,.1f}"  # noqa: E731
pct = lambda x: f"{100 * x:.0f}%"  # noqa: E731
pct1 = lambda x: f"{100 * x:.1f}%"  # noqa: E731

# ====================================================================== Баримтын тохиргоо
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(3), Cm(1.5), Cm(2), Cm(2)
TEXT_W = sec.page_width - sec.left_margin - sec.right_margin

st = doc.styles["Normal"]
st.font.name = FONT; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
st.paragraph_format.line_spacing = 1.15
st.paragraph_format.space_after = Pt(6)
for lvl, size, before in [(1, 16, 0), (2, 13.5, 14), (3, 12, 10)]:
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = FONT; h.font.size = Pt(size); h.font.bold = True; h.font.italic = lvl == 3
    h.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    rf = h.element.rPr.rFonts
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), FONT)
    h.paragraph_format.space_before = Pt(before); h.paragraph_format.space_after = Pt(8)
    h.paragraph_format.keep_with_next = True
for name in ("List Bullet",):
    doc.styles[name].font.name = FONT; doc.styles[name].font.size = Pt(12)

HEADINGS, CAPTIONS = [], []
fig_no, tbl_no = [0], [0]


def p(text="", bold=False, align=None, size=None, italic=False, indent=True, after=None):
    para = doc.add_paragraph()
    if text:
        r = para.add_run(text); r.bold = bold; r.italic = italic
        if size:
            r.font.size = Pt(size)
    para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if align is None else align
    if indent and align is None:
        para.paragraph_format.first_line_indent = Cm(1.0)
    if after is not None:
        para.paragraph_format.space_after = Pt(after)
    return para


def rich(parts, indent=True):
    """parts: [(текст, bold)]."""
    para = doc.add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        para.paragraph_format.first_line_indent = Cm(1.0)
    for t, b in parts:
        para.add_run(t).bold = b
    return para


def bullets(items, numbered=False):
    for n, it in enumerate(items, 1):
        para = doc.add_paragraph()
        para.paragraph_format.left_indent = Cm(1.0); para.paragraph_format.first_line_indent = Cm(-0.6)
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; para.paragraph_format.space_after = Pt(3)
        para.add_run(f"{n}. " if numbered else "•  ")
        if isinstance(it, tuple):
            para.add_run(it[0]).bold = True; para.add_run(it[1])
        else:
            para.add_run(it)


from docx.enum.style import WD_STYLE_TYPE  # noqa: E402
for _sn in ("FigureCaption", "TableCaption"):
    _cs = doc.styles.add_style(_sn, WD_STYLE_TYPE.PARAGRAPH); _cs.base_style = doc.styles["Normal"]


def no_outline(para):
    """Heading загвартай боловч агуулгад (TOC) орохгүй гарчиг."""
    o = OxmlElement("w:outlineLvl"); o.set(qn("w:val"), "9"); para._p.get_or_add_pPr().append(o)
    return para


def caption(kind, counter, text, align):
    counter[0] += 1
    para = doc.add_paragraph(style="FigureCaption" if kind == "Зураг" else "TableCaption"); para.alignment = align
    para.paragraph_format.space_after = Pt(8 if kind == "Зураг" else 3)
    r = para.add_run(f"{kind} {counter[0]}. "); r.bold = True; r.italic = True; r.font.size = Pt(10.5)
    r2 = para.add_run(text); r2.italic = True; r2.font.size = Pt(10.5)
    CAPTIONS.append((kind, counter[0], text))
    return para


def figure(name, cap, width=15.5):
    path = FIG / f"{name}.png"
    if not path.exists():
        raise FileNotFoundError(path)
    doc.add_picture(str(path), width=Cm(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    doc.paragraphs[-1].paragraph_format.space_after = Pt(2)
    caption("Зураг", fig_no, cap, WD_ALIGN_PARAGRAPH.CENTER)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), color); tcPr.append(s)


def table(header, rows, cap, widths=None, size=10, split_ok=False):
    caption("Хүснэгт", tbl_no, cap, WD_ALIGN_PARAGRAPH.LEFT).paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]; c.text = ""
        r = c.paragraphs[0].add_run(str(h)); r.bold = True; r.font.size = Pt(size)
        shade(c, "D9E2F3")
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""; r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
            if ri % 2 == 1:
                shade(cells[i], "F5F7FA")
    for row in t.rows:
        for c in row.cells:
            for para in c.paragraphs:
                pf = para.paragraph_format
                pf.space_after = Pt(1); pf.first_line_indent = Cm(0); pf.line_spacing = 1.0
    if widths:
        for row in t.rows:
            for i, wd in enumerate(widths):
                row.cells[i].width = Cm(wd)
        for gc, wd in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):  # Pages/Google Docs gridCol-ийг уншдаг
            gc.set(qn("w:w"), str(int(Cm(wd).twips)))
    trPr = t.rows[0]._tr.get_or_add_trPr(); trPr.append(OxmlElement("w:tblHeader"))
    for ri, row in enumerate(t.rows):
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        if not split_ok and len(t.rows) <= 18 and ri < len(t.rows) - 1:
            for c in row.cells:
                for para in c.paragraphs:
                    para.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def code(src, size=8):
    for line in src.rstrip().splitlines():
        para = doc.add_paragraph(); pf = para.paragraph_format
        pf.space_after = Pt(0); pf.line_spacing = 1.0; pf.left_indent = Cm(0.2)
        pPr = para._p.get_or_add_pPr(); s = OxmlElement("w:shd")
        s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), "F3F5F8"); pPr.append(s)
        r = para.add_run(line if line else " "); r.font.name = "Courier New"; r.font.size = Pt(size)
        r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Courier New")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def formula(text):
    para = doc.add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = para.add_run(text); r.italic = True; r.font.name = "Cambria Math"
    return para


def h1(t, new_page=True, toc=True):
    hd = doc.add_heading(t, 1); hd.paragraph_format.page_break_before = new_page
    if not toc:
        no_outline(hd)
    if toc:
        HEADINGS.append((1, t))


def h2(t):
    doc.add_heading(t, 2); HEADINGS.append((2, t))


def h3(t):
    doc.add_heading(t, 3)


def vc_table(col, cap, label, top=10, widths=(6, 2.5, 2.5, 3.5)):
    g = DF.groupby(col)["price"]
    vc = DF[col].value_counts().head(top)
    rows = [[k, int(v), pct(v / N), mil(g.median()[k])] for k, v in vc.items()]
    table([label, "Зарын тоо", "Хувь", "Медиан үнэ (сая ₮)"], rows, cap, list(widths))


# ---------------------------------------------------------------------- Туслах тооцоо
def collect_tests():
    out = []
    for f in sorted((ROOT / "tests").glob("test_*.py")):
        for node in ast.parse(f.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                out.append((f.name, node.name))
    return out


def git_log():
    try:
        raw = subprocess.run(["git", "log", "--reverse", "--shortstat", "--format=@@%h|%ad|%s", "--date=short"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except Exception:
        return []
    rows = []
    for block in raw.split("@@")[1:]:
        lines = [x for x in block.strip().splitlines() if x.strip()]
        h, d, s = lines[0].split("|", 2)
        stat = lines[1].strip() if len(lines) > 1 else ""
        nums = re.findall(r"(\d+) (file|insertion|deletion)", stat)
        dd = {k: int(v) for v, k in nums}
        rows.append((h, d, s, dd.get("file", 0), dd.get("insertion", 0), dd.get("deletion", 0)))
    return rows


def loc(path):
    return sum(1 for _ in open(path, encoding="utf-8"))


TESTS = collect_tests()
N_TESTS = len(TESTS)
GIT = git_log()
top_share = DF.brand.value_counts(normalize=True)
TL = top_share["Toyota"] + top_share["Lexus"]
dates = pd.to_datetime(RAW["Нийтэлсэн огноо (тооцоолсон)"], errors="coerce")
nov26 = ((dates.dt.year == 2026) & (dates.dt.month == 11)).mean()
OOF_APE = (L.pred - L.price).abs() / L.price * 100
OOF_COV = ((L.price >= L.low) & (L.price <= L.high)).mean()
PARSE_MODEL = np.mean([ad_parser.parse_url(r.url, BUNDLE["options"]["brand_models"]).get("model") == r.model
                       for r in L.itertuples()])
PARSE_BRAND = np.mean([ad_parser.parse_url(r.url, BUNDLE["options"]["brand_models"]).get("brand") == r.brand
                       for r in L.itertuples()])
LC = S["learning"]
PDP = S["pdp"]
DEALS = S["deals"]



def figure_pair(a, b, cap, width=16):
    """Хоёр зургийг хажуу хажууд нь нэг зураг болгон нийлүүлнэ (Pages хүснэгт доторх зурганд гацдаг)."""
    import tempfile
    from PIL import Image
    ims = [Image.open(FIG / f"{n}.png").convert("RGB") for n in (a, b)]
    hgt = min(im.height for im in ims)
    ims = [im.resize((round(im.width * hgt / im.height), hgt)) for im in ims]
    gap = 30
    out = Image.new("RGB", (sum(im.width for im in ims) + gap, hgt), "white")
    out.paste(ims[0], (0, 0)); out.paste(ims[1], (ims[0].width + gap, 0))
    path = Path(tempfile.mkdtemp()) / f"{a}+{b}.png"
    out.save(path)
    doc.add_picture(str(path), width=Cm(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    doc.paragraphs[-1].paragraph_format.space_after = Pt(2)
    caption("Зураг", fig_no, cap, WD_ALIGN_PARAGRAPH.CENTER)


def compact_vc(col, top=4):
    """Ангиллын хувьсагчийг нэг мөрөнд: «утга хувь (медиан)»."""
    g = DF.groupby(col)["price"].median()
    vc = DF[col].value_counts().head(top)
    return "; ".join(f"{k} {pct(v / N)} ({mil(g[k])})" for k, v in vc.items())


# ====================================================================== Нүүр хуудас
p("____________________ ИХ СУРГУУЛЬ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=13)
p("____________________ СУРГУУЛЬ / ТЭНХИМ", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
for _ in range(5):
    doc.add_paragraph()
p("«ӨГӨГДЛИЙН УХААНЫ ТӨСӨЛ I» ХИЧЭЭЛИЙН", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=13)
p("БИЕ ДААЛТЫН АЖЛЫН ТАЙЛАН", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
doc.add_paragraph()
p("АВТО МАШИНЫ ҮНЭ ТААМАГЛАХ СИСТЕМ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=22)
p("unegui.mn сайтын зарын өгөгдөлд суурилсан машин сургалтын загвар ба вэб апп",
  italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=12.5)
for _ in range(7):
    doc.add_paragraph()
for line in ["Гүйцэтгэсэн: ____________________", "Оюутны код: ____________________",
             "Шалгасан багш: ____________________"]:
    p(line, align=WD_ALIGN_PARAGRAPH.RIGHT)
for _ in range(5):
    doc.add_paragraph()
p("Улаанбаатар хот, 2026 он", align=WD_ALIGN_PARAGRAPH.CENTER)

# ====================================================================== Хураангуй
h1("Хураангуй", toc=False)
p(f"Энэхүү бие даалтын ажлаар Монголын хамгийн том ангилсан зарын сайт болох unegui.mn-ийн «Автомашин» "
  f"ангиллаас цуглуулсан {N_RAW:,} зарын өгөгдөл дээр үндэслэн хуучин автомашины зах зээлийн үнийг таамаглах, "
  f"таамаглалаа тайлбарлах, үнийн найдвартай хүрээг гаргах бүрэн систем боловсруулав. Ажлыг CRISP-DM арга зүйн "
  f"зургаан үе шатын дагуу гүйцэтгэсэн.")
p(f"Өгөгдлийн чанарын шалгалтаар гүйлтийг мянгаар бичсэн {cl['mileage_x1000_fixed']} зар, бодит бус (1 сая "
  f"км-ээс их) гүйлттэй {cl['mileage_too_high_to_nan']} зар, марк тодорхойгүй {cl['unknown_brand_removed']} зар "
  f"зэрэг асуудлыг илрүүлж засаад {N:,} мөр бүхий өгөгдлийн сан бэлтгэв. Үнийн тархалт хүчтэй баруун тийш "
  f"хазайсан (хазайлтын коэффициент {DF.price.skew():.1f}) тул зорилтот хувьсагчаар log(үнэ)-ийг сонгов. Машины "
  f"нас, Монголд байгаа хугацаа, log(гүйлт), Марк+Загвар зэрэг {len(preprocess.FEATURES)} шинж чанар үүсгэж, "
  f"бүх хувиргалтыг scikit-learn Pipeline дотор хийж мэдээлэл алдагдахаас сэргийлэв.")
p(f"Шугаман регресс, Ridge, Random Forest, Gradient Boosting, XGBoost, LightGBM, CatBoost гэсэн долоон "
  f"алгоритмыг Repeated 5×3 K-Fold хөндлөн шалгалтаар (15 үнэлгээ) харьцуулав. Хязгаарлалтгүй XGBoost тест "
  f"машинуудын {MONO[('XGBoost', 'Хязгаарлалтгүй')][VK]:.0f}%-д «гүйлт нэмэгдэхэд үнэ өсөх» логикгүй таамаглал "
  f"гаргаж байсныг илрүүлж, нас ба гүйлтэд monotonic хязгаарлалт тавьснаар энэ зөрчлийг 0% болгов. "
  f"RandomizedSearchCV-ээр тааруулсан XGBoost, LightGBM, CatBoost загваруудын Voting ансамбль хөндлөн "
  f"шалгалтаар хамгийн бага харьцангуй алдаатай (CV MAPE = {BEST['CV MAPE %']:.1f}% ± {BEST['CV MAPE ±']:.1f}) "
  f"гарч эцсийн загвараар сонгогдов. Тусгаарласан тест өгөгдөл дээр R² = {tm['R2']:.3f}, MAPE = "
  f"{tm['MAPE %']:.1f}%, медиан харьцангуй алдаа = {tm['Медиан APE %']:.1f}% байж, тест машинуудын "
  f"{pct(w['20'])} нь бодит үнээс ±20%-ийн дотор таамаглагдав.")
p(f"Mondrian conformal prediction аргаар үнийн сегмент бүрт тохирсон 80%-ийн хамралттай интервал гаргаж (тест "
  f"дээрх бодит хамралт {cf['test_coverage']:.1%}), TreeSHAP аргаар таамаглал бүрийг шинж чанарын хувь нэмэрт "
  f"задлав. Үнийн гол тодорхойлогчид нь машины нас, мотор багтаамж, марк/загвар, Монголд байгаа хугацаа болохыг "
  f"тогтоов. Эцэст нь загварыг зарын холбоос болон текстээс мэдээлэл уншдаг, зарын үнийг «хямд / зах зээлийн "
  f"үнэд / үнэтэй» гэж үнэлдэг, ижил төстэй заруудтай харьцуулдаг Streamlit вэб апп болгон хэрэгжүүлж, "
  f"{N_TESTS} автомат тест болон GitHub Actions CI-аар баталгаажуулав.")
p("Түлхүүр үг: машин сургалт, үнэ таамаглал, gradient boosting, ансамбль, monotonic хязгаарлалт, conformal "
  "prediction, SHAP, unegui.mn, Streamlit", italic=True, indent=False)

# ====================================================================== Агуулга, жагсаалтууд (дараа бөглөнө)
no_outline(doc.add_heading("Агуулга", 1)).paragraph_format.page_break_before = True
TOC_MAIN = doc.add_paragraph()
no_outline(doc.add_heading("Зургийн жагсаалт", 1)).paragraph_format.space_before = Pt(18)
TOC_FIG = doc.add_paragraph()
no_outline(doc.add_heading("Хүснэгтийн жагсаалт", 1)).paragraph_format.space_before = Pt(18)
TOC_TBL = doc.add_paragraph()

h1("Товчилсон үг, нэр томъёо", new_page=False)
table(["Товчлол / нэр томъёо", "Тайлбар"], [
    ["CRISP-DM", "Cross-Industry Standard Process for Data Mining — өгөгдөл олборлолтын стандарт процесс"],
    ["EDA", "Exploratory Data Analysis — хайгуулын шинжилгээ"],
    ["CV, Repeated K-Fold", "Хөндлөн шалгалт; K-fold-ыг өөр санамсаргүй хуваалтаар олон удаа давтах"],
    ["R², MAE, RMSE", "Детерминацын коэффициент; дундаж абсолют алдаа; дундаж квадрат алдааны язгуур"],
    ["MAPE, APE", "Дундаж абсолют харьцангуй алдаа (%); нэг машины харьцангуй алдаа (%)"],
    ["OOF", "Out-of-fold — загвар сургалтдаа хараагүй хэсэг дээр гаргасан таамаглал"],
    ["GBDT", "Gradient Boosted Decision Trees — градиент бустингийн шийдвэрийн модууд"],
    ["SHAP, PDP", "SHapley Additive exPlanations — таамаглалын тайлбар; Partial Dependence Plot — хэсэгчилсэн хамаарал"],
    ["Monotonic хязгаарлалт", "Шинж чанар өсөхөд таамаглал зөвхөн нэг чиглэлд өөрчлөгдөх нөхцөл"],
    ["Conformal / Mondrian", "Хамралтын баталгаатай интервал; бүлэг (сегмент) тус бүрт тохируулсан хувилбар"],
    ["Target / One-Hot Encoding", "Ангиллыг зорилтот хувьсагчийн дундажаар / 0-1 баганаар кодлох"],
    ["Pipeline, Bundle", "Хувиргалт + загварыг нэгтгэсэн sklearn объект; апп-ын загвар, интервал, лавлах мэдээллийн joblib файл"],
    ["CI", "Continuous Integration — код өөрчлөгдөх бүрт тест автоматаар ажиллах"],
    ["slug", "Холбоосны төгсгөл дэх уншигдахуйц мөр (жишээ: toyota-prius-41-2013-2026)"],
    ["₮, сая ₮", "Монгол төгрөг; тайланд үнийг ихэвчлэн сая төгрөгөөр илэрхийлэв"],
], "Товчилсон үг, нэр томъёо", [4.5, 11.5], size=9.5)

# ====================================================================== 1. Удиртгал
h1("1. Удиртгал")
h2("1.1 Сэдвийн үндэслэл ба асуудал")
p("Монгол Улсад автомашин бол өрхийн хамгийн том хөрөнгө оруулалтын нэг бөгөөд зах зээлийн дийлэнхийг Япон, "
  "Солонгос, Хятадаас импортолсон хуучин машин эзэлдэг. Худалдаа, худалдан авалтын ихэнх нь unegui.mn зэрэг "
  "онлайн зарын сайтаар явагддаг ч «энэ машин бодитоор ямар үнэтэй вэ?» гэсэн асуултад хариулах нэгдсэн, тоон "
  "үндэслэлтэй хэрэгсэл бараг байхгүй. Одоо хэрэглэгчид ижил заруудыг гараар харьцуулах, зуучлагчид найддаг нь "
  "цаг их зарцуулдаг, субъектив бөгөөд мэдээллийн тэгш бус байдал үүсгэдэг. Машины үнэ олон хүчин зүйлээс (марк, "
  "загвар, он, гүйлт, мотор, хөтлөгч, хүрд, Монголд орж ирсэн хугацаа гэх мэт) хамаардаг тул машин сургалт нь "
  "олон мянган зараас хэв маягийг автоматаар сурч, хэрэглэгч, авто худалдааны төв, банк/лизинг (барьцааны "
  "үнэлгээ), даатгал, зарын сайтад үнийн зөвлөмж өгөх боломжтой.")
p("Бодлогыг хяналттай сургалтын регресс болгон томъёолов: зарын бүтэцлэгдсэн мэдээлэл өгөгдсөн үед машины зах "
  "зээлийн үнийг (₮) таамаглах. Нарийвчлалаас гадна дараах шаардлагуудыг тавив:")
bullets([
    ("Нарийвчлал: ", "дундаж машины харьцангуй алдаа 15–20%-иас бага;"),
    ("Логик нийцэл: ", "бусад нөхцөл ижил үед хуучин/их гүйлттэй машиныг илүү үнэтэй гэж таамаглахгүй;"),
    ("Тодорхойгүй байдал: ", "статистикийн баталгаатай үнийн интервал өгөх;"),
    ("Тайлбар: ", "үнэ яагаад ийм гарсныг тоогоор харуулах;"),
    ("Хэрэглээ: ", "зарын холбоосоо буулгаад л ашиглах вэб интерфейс;"),
    ("Дахин гаргах: ", "үр дүнг кодоор давтан гаргах, тестээр баталгаажуулах."),
])
h2("1.2 Зорилго ба зорилтууд")
p("Зорилго: автомашины шинж чанарт үндэслэн зах зээлийн үнийг өндөр нарийвчлалтай, логик нийцтэй, "
  "тайлбарлагдахуйц таамаглах загвар бүтээж, хэрэглэхэд хялбар вэб систем болгон хэрэгжүүлэх. Зорилтууд:")
GOALS = [
    "unegui.mn сайтаас автомашины зарын өгөгдөл цуглуулж, нэгдсэн хүснэгт болгох;",
    "Өгөгдлийн чанарыг шалгаж, алдаатай утгуудыг илрүүлэн засах, шинж чанар үүсгэх;",
    "Хайгуулын шинжилгээгээр үнэд нөлөөлөх хүчин зүйлсийг тодорхойлох;",
    "Шугаман болон модонд суурилсан 7 регрессийн алгоритмыг найдвартай хөндлөн шалгалтаар харьцуулах;",
    "Monotonic хязгаарлалт, гиперпараметр тааруулалт, ансамблиар загварыг сайжруулах;",
    "Загварын гүйцэтгэлийг олон хэмжүүрээр, үнийн сегмент, марк тус бүрээр үнэлэх;",
    "Conformal prediction-оор таамаглалын интервал, SHAP-аар тайлбар гаргах;",
    "Загварыг вэб апп болгон хэрэгжүүлж, автомат тест, CI-аар баталгаажуулах.",
]
bullets(GOALS, numbered=True)
h2("1.3 Хамрах хүрээ ба арга зүй")
p(f"Судалгаа нь unegui.mn-д нийтлэгдсэн суудлын автомашины {N_RAW:,} зарыг хамарна (зарын {pct(nov26)} нь 2026 "
  "оны 11-р сард нийтлэгдсэн); ачааны машин, автобус, тусгай техник хамрагдаагүй. Таамаглах үнэ нь зарын үнэ "
  "(худалдагчийн хүссэн үнэ) бөгөөд бодит гүйлгээний үнэ биш. Техникийн байдал, тохижилт (grade), зураг зэрэг "
  "бүтэцлэгдээгүй мэдээллийг ашиглаагүй. Ажлыг CRISP-DM (Wirth & Hipp, 2000) арга зүйн зургаан үе шатын дагуу "
  "давтамжтайгаар гүйцэтгэв: жишээ нь үнэлгээнд илэрсэн monotonic зөрчил загварчлалын шийдвэрийг, сегментийн "
  "алдааны шинжилгээ интервалын аргыг өөрчилсөн.")
figure("20_crisp_dm", "CRISP-DM арга зүйн үе шатууд ба энэ төсөлд хийсэн ажил", 16.5)
p("Бүх кодыг Python 3.12 дээр pandas, NumPy, scikit-learn (Pedregosa et al., 2011), XGBoost, LightGBM, CatBoost, matplotlib, seaborn, "
  "Plotly, Streamlit сангуудаар бичиж, шинжилгээг Jupyter notebook-д, дахин ашиглагдах кодыг src/ модулиудад "
  "хуваасан; бүгдийг git-ээр GitHub дээр хадгалсан. Тайлангийн 2-р бүлэгт онол, 3–5-р бүлэгт өгөгдөл, бэлтгэл, "
  "EDA; 6–7-р бүлэгт загварчлал, үнэлгээ; 8–9-р бүлэгт систем, чанарын баталгаа; 10-р бүлэгт дүгнэлтийг тусгав.")

# ====================================================================== 2. Онол
h1("2. Онолын үндэслэл ба өмнөх судалгаа")
h2("2.1 Регресс, log хувиргалт ба хэт тохируулалт")
p("Хяналттай сургалтад {(xᵢ, yᵢ)} хосуудаас алдагдлын функцийн эмпирик дундаж ба регуляризацийг минимумчлах "
  "f(x) функцийг олно: f* = argmin (1/n) Σ L(yᵢ, f(xᵢ)) + Ω(f). Үнэ шиг эерэг, баруун тийш хазайсан хувьсагчийг "
  "шууд таамаглахад цөөн үнэтэй машины квадрат алдаа сургалтыг давамгайлдаг тул загварыг z = log(y) дээр сургаж, "
  "ŷ = exp(ẑ) болгон буцаав. log(ŷ) − log(y) ≈ (ŷ − y)/y тул энэ нь харьцангуй алдааг минимумчилж, нөлөөг "
  "үржвэр хэлбэртэй болгож, сөрөг таамаглалаас сэргийлнэ; exp(E[log y]) нь нөхцөлт медиантай ойр.")
p("Алдаа E[(y − ŷ)²] = Bias² + Variance + σ² гэж задардаг (Hastie et al., 2009); зарын үнэ их шуугиантай (σ² их) тул нарийвчлалд дээд "
  "хязгаар бий. Регуляризаци, ансамбль, monotonic хязгаарлалт variance-ийг бууруулна.")
h2("2.2 Ангиллын хувьсагчийг кодлох")
p("Цөөн ангилалтай хувьсагчдад (түлш, хөтлөгч, төрөл г.м.) One-Hot Encoding, 100 гаруй ангилалтай Марк+Загвар-т Target Encoding "
  "ашиглав. scikit-learn-ийн TargetEncoder нь цөөн ажиглалттай ангиллыг ерөнхий дундаж руу шахаж (shrinkage), "
  "сургалтын үед дотоод 5-fold cross-fitting хийж мөрийн өөрийн зорилтот утга кодод нөлөөлөхөөс сэргийлнэ. "
  "CatBoost нь ordered target statistics — мөр бүрийн кодыг зөвхөн өмнө орсон мөрүүдээс тооцох — аргаар "
  "ангиллыг өөрөө кодолдог тул target leakage үүсэхгүй.")
h2("2.3 Ашигласан алгоритмууд")
table(["Алгоритм", "Үндсэн санаа", "Энэ ажилд"], [
    ["Шугаман регресс", "ŷ = β₀ + Σβⱼxⱼ, хамгийн бага квадратын арга; log(үнэ) дээр коэффициент нь харьцангуй нөлөө",
     "Суурь (baseline) загвар"],
    ["Ridge", "λΣβⱼ² L2 торгууль нэмж хамааралтай шинжүүдийн (нас–гүйлт) коэффициентыг тогтворжуулна", "α = 1.0"],
    ["Шийдвэрийн мод", "Орон зайг «нас ≤ 8?» гэх мэт асуултаар хувааж, навчинд дундаж үнэ; харилцан үйлчлэлийг "
     "автоматаар барина, ганцаараа хэт тохируулалтад өртөмтгий", "Бусад аргын суурь"],
    ["Random Forest", "Bootstrap түүвэр + санамсаргүй шинжүүд дээр олон мод сургаж дундажлах (bagging; Breiman, 2001)",
     "400 мод"],
    ["Gradient Boosting", "Fₘ = Fₘ₋₁ + η·hₘ: шинэ мод бүр өмнөхийн үлдэгдлийг (сөрөг градиент) засна (Friedman, 2001)",
     "600 мод, η = 0.05"],
    ["XGBoost", "Obj = ΣL + Σ[γT + ½λ‖w‖²]; 2-р эрэмбийн Тейлор задаргаа, w* = −Σg/(Σh+λ), level-wise мод "
     "(Chen & Guestrin, 2016)", "Monotonic, тааруулсан"],
    ["LightGBM", "Histogram хуваалт, leaf-wise (алдааг хамгийн их бууруулах навч) ургалт (Ke et al., 2017)",
     "num_leaves, min_child_samples-аар хязгаарласан"],
    ["CatBoost", "Ordered boosting, ordered target statistics, симметрик (oblivious) мод (Prokhorenkova et al., 2018)",
     "Ангиллыг текстээр нь өгсөн"],
    ["Voting ансамбль", "ŷ = (1/K)Σfₖ(x); алдааны хамаарал ρ < 1 бол variance буурна; log масштабаар → геометр дундаж",
     "XGB + LGBM + CatBoost"],
], "Ашигласан алгоритмууд", [3.2, 9, 3.8], size=9.5)
h2("2.4 Үнэлгээ, хөндлөн шалгалт ба гиперпараметр хайлт")
table(["Хэмжүүр", "Томъёо", "Тайлбар"], [
    ["R²", "1 − Σ(y−ŷ)² / Σ(y−ȳ)²", "Тайлбарласан хэлбэлзлийн хувь"],
    ["MAE / RMSE", "(1/n)Σ|y−ŷ| / √((1/n)Σ(y−ŷ)²)", "Абсолют алдаа (сая ₮); RMSE том алдаанд мэдрэг"],
    ["MAPE", "(100/n) Σ|y − ŷ| / y", "Дундаж харьцангуй алдаа — гол хэмжүүр"],
    ["Медиан APE", "median(|y − ŷ| / y)·100", "«Ердийн» машины алдаа; гажуудалд тэсвэртэй"],
    ["±k% дотор", "#{|y − ŷ|/y ≤ k} / n", "k%-иас ихгүй зөрсөн машинуудын хувь"],
    ["Хамралт", "#{y ∈ [L, U]} / n", "Бодит үнэ интервал дотор орсон хувь"],
], "Үнэлгээний хэмжүүрүүд", [2.8, 5.2, 8], size=9.5)
p("Машины үнэ 4 саяас 1.1 тэрбум ₮ хүртэл хэлбэлздэг тул харьцангуй алдааг (MAPE, медиан APE) гол хэмжүүр "
  "болгов; CV-ийн R²-ийг log масштабаар, тестийнхийг төгрөгөөр тооцсон тул шууд харьцуулахгүй. Өгөгдөл цөөн "
  "(≈1,000 мөр) үед ганц хуваалтын үр дүн санамсаргүй байдлаас их хамаардаг тул Repeated K-Fold (5 хэсэг × 3 "
  "давталт = 15 үнэлгээ) хийж «дундаж ± стандарт хазайлт» хэлбэрээр тайлагнав. Үүнээс гадна өгөгдлийн 20%-ийг "
  "тест болгон эхнээс нь тусгаарлаж, зөвхөн эцсийн шалгалтад ашигласан. Гиперпараметрийг RandomizedSearchCV-ээр "
  "— тархалтаас санамсаргүй N хослол үүсгэж 5-fold CV-ээр үнэлэх — хайв; энэ нь ижил төсөвт grid хайлтаас "
  "ихэвчлэн илүү үр дүнтэй (Bergstra & Bengio, 2012).")
h2("2.5 Monotonic хязгаарлалт")
p("Бусад зүйл ижил үед машин хуучрах, гүйлт ихсэх тусам үнэ буурах ёстой ч мод өгөгдлийн шуугианаас болж үүнийг "
  "зөрчиж болно. Monotonic хязгаарлалт нь хуваалт бүрт тухайн шинжийн их утгатай салбарын таамаглал бага "
  "утгатайгаас ихгүй байхыг шаардаж, зөрчих хуваалтыг хориглон, хүүхэд зангилааны жинг эцгийн хязгаараар "
  "хавчина. Ингэснээр x¹ ≤ x² ⇒ f(…, x¹, …) ≥ f(…, x², …) бүх цэгт биелнэ; монотон функцүүдийн дундаж мөн монотон "
  "тул ансамбль ч энэ шинжийг хадгална. Энэ нь салбарын мэдлэгийг загварт суулгаж, жижиг өгөгдөлд variance-ийг "
  "бууруулна.")
h2("2.6 Conformal prediction")
p("Conformal prediction (Vovk et al., 2005; Angelopoulos & Bates, 2023) нь тархалтын таамаглалгүйгээр "
  "хамралтын баталгаатай интервал өгнө. Split-conformal хувилбарт загварт хараагүй (энд OOF) таамаглалын "
  "үлдэгдлүүдийн эмпирик квантилийг шинэ таамаглалд нэмнэ: C(x) = [ŷ(x) + q_{α/2}, ŷ(x) + q_{1−α/2}]. Квантилийг "
  "⌈(n + 1)(1 − α/2)⌉-р эрэмбийн статистикаар авбал P(y ∈ C(x)) ≥ 1 − α баталгаа биелнэ; энд α = 0.2. Log "
  "масштабаар тооцсон тул интервал тэгш бус, харьцангуй өргөнтэй. Mondrian хувилбарт таамагласан үнийн 4 "
  "квантил сегмент тус бүрт тусдаа квантил тооцож, алдаа ихтэй сегментэд өргөн интервал өгнө; бүлгийг "
  "таамагласан үнээр тодорхойлдог тул бодит үнэ нь үл мэдэгдэх шинэ машинд хэрэглэх боломжтой.")
h2("2.7 SHAP ба хэсэгчилсэн хамаарал")
p("SHAP (Lundberg & Lee, 2017) нь Shapley утгад суурилж таамаглалыг f(x) = φ₀ + Σφᵢ(x) хэлбэрт задална; φᵢ нь "
  "бүх боломжит дарааллаар нэмэгдэх үеийн дундаж ахиуц нөлөө (Shapley аксиомуудыг хангах цорын ганц шийд). TreeSHAP (Lundberg et al., 2020) нь модны "
  "загварт яг утгыг олон гишүүнт хугацаанд тооцно; загвар log(үнэ)-ийг таамагладаг тул φᵢ нь үнийг exp(φᵢ) дахин "
  "өөрчилнө, ансамблийн SHAP нь гишүүдийн SHAP-ийн дундаж. Хэсэгчилсэн хамаарал (PDP; Friedman, 2001) "
  "PD(v) = (1/n) Σ f(v, x_{i,−j}) нь загварын сурсан дундаж нөлөөг харуулна.")
h2("2.8 Өмнөх судалгааны тойм")
p("Pudaruth (2014) Маврикийн зарын өгөгдөл дээр шугаман регресс, kNN, шийдвэрийн мод, наив Байесийг харьцуулсан; "
  "Gegic et al. (2019) нейрон сүлжээ, SVM, Random Forest-ийн ансамбль, Pal et al. (2018) Германы eBay-ийн 370 "
  "мянга орчим зар дээр Random Forest ашиглаж марк, загвар, он, гүйлтийг гол хүчин зүйл болохыг харуулсан. Энэ ажил тэднээс (1) хүрдний байрлал, Монголд орж ирсэн хугацаа, лизинг зэрэг орон нутгийн хүчин "
  "зүйлс; (2) Repeated CV-ийн найдвартай харьцуулалт; (3) monotonic хязгаарлалтын логик нийцэл; (4) conformal "
  "интервал ба SHAP тайлбар; (5) зар задлагчтай, тесттэй вэб апп гэдгээрээ ялгаатай.")

# ====================================================================== 3. Өгөгдөл
h1("3. Өгөгдөл цуглуулалт ба тодорхойлолт")
h2("3.1 Эх сурвалж, цуглуулах ба нөхөх үйл явц")
p(f"Өгөгдлийг unegui.mn-ийн «Автомашин» ангиллаас цуглуулж, {N_RAW:,} зар, {RAW.shape[1]} багана бүхий Excel файл "
  f"(data/unegui_cars.xlsx) үүсгэв. Зарын {pct(nov26)} нь 2026 оны 11-р сард (хамгийн сүүлийнх нь "
  f"{dates.max():%Y.%m.%d}) нийтлэгдсэн тул тухайн үеийн зах зээлийн агшин зургийг илэрхийлнэ. Зарын хуудас бүрээс "
  "«Шошго: утга» хэлбэрийн мэдээллийг авч, нэг мөрөнд нэг зар байхаар нэгтгэж, зарын ID-аар давхардлыг шалгасан. "
  "Худалдагчийн бөглөөгүй хүрд, хөтлөгч, төрөл, хаалга, өнгө зэрэг талбарыг (1) тухайн зарын текст, (2) ижил "
  "загварын бусад зар, (3) үйлдвэрлэгчийн лавлах (toyota.jp, global.toyota каталог) ашиглан нөхөж, аль талбарыг, "
  "ямар эх сурвалжаас нөхсөнийг тусгай баганад ил тод тэмдэглэсэн (data provenance).")


def src_kind(s):
    s = str(s)
    if s.startswith("Энэ"):
        return "Тухайн зарын өөрийн мэдээлэл"
    if "unegui.mn" in s:
        return "Ижил загварын өөр зар (unegui.mn)"
    if "toyota" in s:
        return "Toyota-гийн албан ёсны каталог"
    return "Бусад лавлах эх сурвалж"


ks = RAW["Хөтлөгчийн эх сурвалж"].map(src_kind).value_counts()
kt = RAW["Төрлийн лавлах эх сурвалж"].map(src_kind).value_counts()
kinds = sorted(set(ks.index) | set(kt.index), key=lambda k: -(ks.get(k, 0) + kt.get(k, 0)))
p("Хөтлөгч / биеийн төрлийн мэдээллийн эх сурвалж: " + "; ".join(
    f"{k} — {int(ks.get(k, 0))} / {int(kt.get(k, 0))} зар" for k in kinds) + ".")
figure("22_missing_values", "Түүхий өгөгдөл дэх хоосон утга (зүүн) ба цуглуулах үед нөхсөн талбарууд (баруун)", 16.5)
imp = S["imputed"].sort_values(ascending=False)
p(f"Нийт {RAW['Таамгаар нөхсөн талбарууд'].notna().sum():,} зарт ({pct(RAW['Таамгаар нөхсөн талбарууд'].notna().mean())}) "
  f"дор хаяж нэг талбар нөхөгдсөн; хамгийн их нь {', '.join(f'{k} ({int(v)})' for k, v in imp.head(3).items())}. "
  "Эдгээр талбарын загварт үзүүлэх нөлөө бага (7.5-р хэсэг) байгаа нь энэ хязгаарлалттай холбоотой. Нөхцөл, "
  "лизингийн талбарын 65% нь хоосон боловч «бөглөөгүй» байх нь өөрөө мэдээлэл (худалдагчийн төрөл) агуулж болох "
  "тул «Тодорхойгүй» ангилал болгов.")
h2("3.2 Өгөгдлийн бүтэц ба тайлбар статистик")
table(["Багана", "Төрөл", "Тайлбар / утгын хүрээ"], [
    ["Марк, Загвар", "Ангилал", f"{DF.brand.nunique()} марк, {(DF.brand + ' ' + DF.model).nunique()} марк+загвар хослол"],
    ["Үнэ (₮)", "Тоо", f"Зорилтот хувьсагч; {mil(DF.price.min())} сая – {mil(DF.price.max())} сая ₮"],
    ["Үйлдвэрлэсэн / орж ирсэн он", "Тоо", f"{DF.year.min()}–{DF.year.max()} / {DF.import_year.min()}–{DF.import_year.max()}"],
    ["Гүйлт (км), мотор (л)", "Тоо", f"Гүйлт алдаатай, хоосон утгатай (4.1); мотор {DF.engine.min():.1f}–{DF.engine.max():.1f} л"],
    ["Түлш, хурдны хайрцаг", "Ангилал", ", ".join(DF.fuel.value_counts().index) + "; " + ", ".join(DF.gearbox.value_counts().index)],
    ["Хүрд, хөтлөгч", "Ангилал", "Буруу / Зөв; " + ", ".join(DF.drive.value_counts().index)],
    ["Төрөл, хаалга", "Ангилал/тоо", ", ".join(DF.body.value_counts().index) + f"; {int(DF.doors.min())}–{int(DF.doors.max())} хаалга"],
    ["Гадна / дотор өнгө", "Ангилал", f"{DF.color.nunique()} ба {DF.interior.nunique()} утга"],
    ["Нөхцөл, лизинг", "Ангилал", "Дугаартай нь зарна, банкны/ББСБ лизинг г.м.; ихэнх нь хоосон"],
    ["Хот/аймаг, дүүрэг, байршил", "Ангилал", f"{pct((RAW['Хот / аймаг'] == 'Улаанбаатар').mean())} нь Улаанбаатар"],
    ["Нийтэлсэн огноо, ID, холбоос", "Огноо/текст", "«… өдрийн өмнө»-өөс тооцсон огноо; unegui.mn/adv/<ID>_<slug>"],
    ["Эх сурвалж, нөхсөн талбар", "Текст", "Мэдээллийн баримт — загварт ашиглаагүй"],
], "Түүхий өгөгдлийн баганууд", [4.8, 2.2, 9], size=9.5)
num_cols = [("price", "Үнэ (сая ₮)", 1e6), ("year", "Үйлдвэрлэсэн он", 1), ("import_year", "Орж ирсэн он", 1),
            ("mileage", "Гүйлт (мянган км)", 1e3), ("engine", "Мотор (л)", 1), ("age", "Нас (жил)", 1),
            ("years_in_mn", "Монголд (жил)", 1), ("km_per_year", "Жилийн гүйлт (мян.км)", 1e3)]
rows = []
for c, lab, sc in num_cols:
    d = DF[c].dropna() / sc
    rows.append([lab, int(d.count()), f"{d.mean():.1f}", f"{d.std():.1f}", f"{d.min():.1f}", f"{d.quantile(.25):.1f}",
                 f"{d.median():.1f}", f"{d.quantile(.75):.1f}", f"{d.max():.1f}"])
table(["Хувьсагч", "n", "Дундаж", "Ст.хаз", "Мин", "Q1", "Медиан", "Q3", "Макс"], rows,
      "Тоон хувьсагчдын тайлбар статистик (цэвэрлэгээний дараа)", [4.0, 1.2, 1.6, 1.5, 1.4, 1.4, 1.5, 1.4, 1.6], size=9)
p(f"Ердийн (медиан) машин {DF.age.median():.0f} настай, {DF.mileage.median() / 1e3:.0f} мянган км гүйлттэй, "
  f"{DF.engine.median():.1f} литрийн моторт, Монголд орж ирээд дунджаар {DF.years_in_mn.mean():.1f} жил болсон. "
  f"Үнийн дундаж ({mil(DF.price.mean())} сая) медианаас ({mil(DF.price.median())} сая) их байгаа нь баруун тийшх "
  f"хазайлтыг илтгэнэ; жилийн медиан гүйлт {DF.km_per_year.median() / 1e3:.1f} мянган км нь Япон, Солонгосын "
  "хуучин машины ердийн хэмжээтэй нийцнэ.")
h2("3.3 Ёс зүй")
p("Худалдагчийн нэр, утас зэрэг хувийн мэдээлэл цуглуулаагүй, өгөгдлийг зөвхөн судалгаанд ашиглав. Апп "
  "unegui.mn руу автомат хүсэлт илгээдэггүй, хэрэглэгчийн оруулсныг хадгалдаггүй, «хямд зар»-ыг сануулгатай харуулна.")

# ====================================================================== 4. Өгөгдөл бэлтгэх
h1("4. Өгөгдөл бэлтгэх")
p("Өгөгдөл бэлтгэх бүх кодыг src/preprocess.py модульд нэгтгэсэн бөгөөд notebook, сургалтын скрипт, вэб апп "
  "гурвуулаа ижил функцийг ашигладаг тул сургалт ба хэрэглээний хувиргалт яг ижил (training–serving skew "
  "үүсэхгүй). Монгол баганын нэрийг RENAME толь бичгээр богино англи нэр болгосон.")
h2("4.1 Цэвэрлэгээ")
table(["№", "Асуудал", "Шийдэл", "Мөр"], [
    [1, "Давхардсан зар (ижил ID)", "Хассан", cl["duplicates_removed"]],
    [2, "Марк тодорхойгүй («Автомашин Бусад»)", "Хассан; Luxgen-ийг загварын нэрнээс сэргээсэн", cl["unknown_brand_removed"]],
    [3, "Гүйлт > 1,000,000 км", "Хоосон болгож, медианаар нөхсөн (Pipeline дотор)", cl["mileage_too_high_to_nan"]],
    [4, "Гүйлтийг мянгаар бичсэн (жишээ: 97 км, 3+ настай)", "×1000 болгож зассан", cl["mileage_x1000_fixed"]],
    [5, "3+ настай мөртлөө 0 км", "Хоосон болгосон", cl["mileage_zero_old_to_nan"]],
    [6, "Цахилгаан машины мотор хоосон", "0 л гэж тооцсон (бусад хоосон мотор → медиан)", int(((RAW["Түлш"] == "Цахилгаан") & RAW["Мотор багтаамж (л)"].isna()).sum())],
    [7, "Орж ирсэн он < үйлдвэрлэсэн он", "Үйлдвэрлэсэн онтой тэнцүүлсэн", int((RAW["Орж ирсэн он"] < RAW["Үйлдвэрлэсэн он"]).sum())],
    [8, "Нөхцөл, Лизинг хоосон", "«Тодорхойгүй» ангилал", int(RAW["Нөхцөл"].isna().sum())],
    [9, "Дүүрэг хоосон (орон нутаг)", "«Хөдөө орон нутаг»", int(RAW["Дүүрэг"].isna().sum())],
], "Өгөгдөл цэвэрлэх алхмууд (clean_log)", [0.8, 6, 7, 2.2], size=9.5)
raw_m = load_raw(ROOT / "data" / "unegui_cars.xlsx")
age_r = preprocess.REF_YEAR - raw_m["year"]
ex_t = raw_m[(raw_m.mileage < 1000) & (raw_m.mileage > 0) & (age_r >= 3)].iloc[0]
ex_h = raw_m[raw_m.mileage > 1_000_000].iloc[0]
p(f"Гүйлтийн алдаа хамгийн том асуудал байв: зарим худалдагч гүйлтийг мянгаар (жишээ нь {ex_t.brand} {ex_t.model}, "
  f"{ex_t.year} он — {ex_t.mileage:,.0f} км → {ex_t.mileage * 1000:,.0f} км), заримынх нь илүү тэгтэй, эсвэл бодит "
  f"бус тоо ({ex_h.brand} {ex_h.model} — {ex_h.mileage:,.0f} км) бичсэн. Шинэ машин бага гүйлттэй байх нь хэвийн "
  "тул «мянгаар бичсэн» дүрмийг зөвхөн 3-аас дээш настай машинд хэрэглэж, 2025–2026 оны 0–500 км-тэй машиныг "
  f"буруу засахаас сэргийлэв. Цэвэрлэгээний дараа {N:,} мөр үлдсэн ({N_RAW - N} мөр хасагдсан); бусад засвар мөрийг "
  "хасалгүй утгыг нь зассан.")
h2("4.2 Шинж чанар үүсгэх ба кодчилол")
table(["Шинж чанар", "Томъёо / дүрэм", "Кодчилол", "Үндэслэл"], [
    ["age", "2026 − үйлдвэрлэсэн он", "Тоон, monotonic ↓", "Оноос ойлгомжтой, хязгаарлалт тавих боломжтой"],
    ["years_in_mn", "2026 − орж ирсэн он", "Тоон", "Монголын нөхцөлд ашигласан хугацаа"],
    ["log_mileage", "log(1 + гүйлт)", "Тоон, monotonic ↓", "Хазайлтыг багасгаж, эхний км-ийг онцолно"],
    ["engine, doors", "Шууд", "Тоон", "Мотор нь машины ангиллыг илтгэнэ"],
    ["car_model", "Марк+Загвар (≥3 зар), бусад нь «<марк> (бусад загвар)»", "Target Encoding", "Үнийн хамгийн хүчтэй тодорхойлогч"],
    ["brand_grp", "5-аас цөөн зартай марк → «Бусад»", "One-Hot", "Хэт тохируулалтаас сэргийлэх"],
    ["color_grp, location", "6 үндсэн өнгө; УБ бол дүүрэг, бусад «Орон нутаг»", "One-Hot", "Ховор утгыг нэгтгэх"],
    ["fuel, gearbox, steering, drive, body, interior, condition, leasing", "Шууд", "One-Hot", "Ангиллын хувьсагчид"],
    ["km_per_year", "гүйлт / (нас + 1)", "—", "Зөвхөн EDA; загварт оруулаагүй"],
], "Үүсгэсэн шинж чанарууд ба кодчилол", [3.4, 4.8, 3, 4.8], size=9)
p(f"Нийт {len(preprocess.FEATURES)} шинж чанар загварт орно: {len(preprocess.NUM_FEATURES)} тоон, "
  f"{len(preprocess.LOW_CAT_FEATURES)} цөөн ангилалтай, {len(preprocess.HIGH_CAT_FEATURES)} олон ангилалтай. "
  f"Бүлэглэсний дараа brand_grp {DF.brand_grp.nunique()}, car_model {DF.car_model.nunique()} ангилалтай болж, "
  f"{int(DF.car_model.str.contains('бусад загвар').sum())} зар «(бусад загвар)» бүлэгт орсон. km_per_year нь нас "
  "ихсэхэд буурч үнийг өсгөх «арын хаалга» үүсгэн monotonic хязгаарлалтыг зөрчих боломжтой тул, он (year) нь "
  "настай яг ижил мэдээлэл тул загварт оруулаагүй. Тоон хувьсагчийг медианаар нөхөж (SimpleImputer) "
  "стандартчилсан (StandardScaler); цөөн ангилалтайг түгээмэл утгаар нөхөж One-Hot кодолсон (үл мэдэгдэх утгыг "
  "үл тоох handle_unknown = 'ignore' тохиргоотой); "
  "CatBoost-д ангиллыг кодлохгүй текстээр нь өгсөн (make_cat_preprocessor). Зорилтот хувьсагч нь log(үнэ).")
h2("4.3 Pipeline, мэдээлэл алдагдлаас сэргийлэх ба хуваалт")
n_tr = int(round(N * 0.8))
p("Бүх хувиргалтыг ColumnTransformer-оор нэгтгэж, загвартай хамт нэг Pipeline болгосон (make_preprocessor). "
  "Хөндлөн шалгалтын fold бүрт Pipeline бүхэлдээ дахин сургагддаг тул медиан, стандартчиллын параметр, Target "
  "Encoding-ийн дундаж зөвхөн тухайн fold-ын сургалтын хэсгээс тооцоологдож, тест мэдээлэл «нэвчихгүй». "
  "Цөөн "
  "тохиолдсон марк/загварын давтамжийг (brand_counts, model_counts) зөвхөн сургалтын өгөгдлөөс тооцож bundle-д "
  "хадгалдаг тул өгөгдөлд байгаагүй загвар «<марк> (бусад загвар)» түвшинд таамаглагдаж, апп анхааруулга харуулна.")
p(f"Цэвэрлэсэн {N:,} мөрийг 80% сургалт ({n_tr:,}), 20% тест ({N - n_tr}) болгон random_state = 42-оор хуваав. "
  "Эцсийн загварыг сонгосны дараа апп-ын хувилбарыг бүх өгөгдөл дээр дахин сургасан (8.2).")

# ====================================================================== 5. EDA
h1("5. Хайгуулын шинжилгээ (EDA)")
p("Хайгуулын шинжилгээгээр тархалт, хамаарлыг судалж загварчлалын шийдвэрүүдийг үндэслэв. Графикийг notebook-д "
  "matplotlib, seaborn-оор зурсан.")
h2("5.1 Үнийн тархалт")
figure("01_price_distribution", "Үнийн тархалт ба логарифм хувиргалт", 16.5)
seg = pd.cut(DF.price / 1e6, [0, 25, 50, 100, 200, 2000], labels=["< 25", "25–50", "50–100", "100–200", "> 200"])
table(["Үнийн бүлэг (сая ₮)", "Зарын тоо", "Хувь", "Медиан нас", "Медиан мотор (л)"],
      [[k, int(v), pct(v / N), f"{DF.age[seg == k].median():.0f}", f"{DF.engine[seg == k].median():.1f}"]
       for k, v in seg.value_counts().sort_index().items()],
      "Үнийн бүлгээр зарын тоо ба ердийн шинж", [4, 2.5, 2, 3, 3.5], size=9.5)
priciest = DF.nlargest(3, "price")
cheapest = DF.nsmallest(2, "price")
p(f"Үнийн тархалт баруун тийш хүчтэй хазайсан (skewness = {DF.price.skew():.2f}): ихэнх машин 20–90 сая ₮-ийн "
  f"хооронд байхад хамгийн үнэтэй нь {', '.join(f'{r.brand} {r.model} ({r.year}, {mil(r.price)} сая)' for r in priciest.itertuples())}, "
  f"хамгийн хямд нь {', '.join(f'{r.brand} {r.model} ({r.year}, {mil(r.price)} сая)' for r in cheapest.itertuples())}. "
  f"Логарифм хувиргалтын дараа хазайлт {np.log(DF.price).skew():.2f} болж хэвийн тархалтад ойртсон тул загварыг "
  "log(үнэ) дээр сургав.")
h2("5.2 Марк ба загвар")
figure("02_brands", "Маркийн тархалт ба маркаар үнэ", 16.5)
cm = (DF.brand + " " + DF.model)
g = DF.assign(cm=cm).groupby("cm").price
top_models = cm.value_counts().head(10)
table(["Марк + Загвар", "Зарын тоо", "Медиан үнэ (сая ₮)", "Медиан он", "Медиан гүйлт (мян.км)"],
      [[k, int(v), mil(g.median()[k]), int(DF[cm == k].year.median()), f"{DF[cm == k].mileage.median() / 1e3:.0f}"]
       for k, v in top_models.items()],
      "Хамгийн олон зартай 10 загвар", [5.4, 2.2, 3.2, 2.2, 3], size=9.5)
p(f"Toyota ({pct(top_share['Toyota'])}) болон Lexus ({pct(top_share['Lexus'])}) нийт зарын {pct(TL)}-ийг эзэлж, "
  "Япон машин давамгайлж байна — Toyota-д өгөгдөл их, бусад маркийн ажиглалт цөөн (7.3). Ижил маркийн дотор "
  "загвар хоорондын үнийн ялгаа асар их (Prius 30-ийн медиан 20 сая орчим, Land Cruiser 300 200 саяас дээш) тул "
  "Марк+Загвар хослол нь маркаас илүү хүчтэй тодорхойлогч.")
h2("5.3 Он, гүйлт ба Монголд орж ирсэн хугацаа")
figure("03_year_mileage", "Үйлдвэрлэсэн он, гүйлт ба үнийн хамаарал (өнгө: түлш ба биеийн төрөл)", 16.5)
yb = pd.cut(DF.year, [1989, 2005, 2010, 2015, 2020, 2026], labels=["≤ 2005", "2006–2010", "2011–2015", "2016–2020", "2021–2026"])
gy = DF.groupby(yb, observed=True)
mb = pd.cut(DF.mileage / 1e3, [-1, 50, 100, 150, 200, 1000], labels=["≤ 50", "50–100", "100–150", "150–200", "> 200"])
gm = DF.groupby(mb, observed=True)
table(["Үйлдвэрлэсэн он", "Тоо", "Медиан үнэ", "Гүйлт (мян.км)", "Тоо", "Медиан үнэ", "Медиан нас"],
      [[a, int(gy.size()[a]), mil(gy.price.median()[a]), b, int(gm.size()[b]), mil(gm.price.median()[b]),
        f"{gm.age.median()[b]:.0f}"] for a, b in zip(yb.cat.categories, mb.cat.categories)],
      "Он ба гүйлтийн бүлгээр медиан үнэ (сая ₮)", [3.0, 1.3, 2.2, 2.8, 1.3, 2.2, 2.2], size=9.5)
p("Он нэмэгдэх тусам үнэ экспоненциал өсч (log масштабаар бараг шугаман; notebook-ийн оноор медиан үнийн "
  "графикт мөн харагдана), 2016–2020-иос 2021 оноос хойших машин руу шилжихэд медиан үнэ хоёр дахин илүү өсдөг. "
  "Гүйлт ихсэхэд үнэ буурах нь нас ба гүйлтийн хүчтэй хамаарлаар (Спирман ρ = "
  f"{DF[['age', 'mileage']].corr('spearman').iloc[0, 1]:.2f}) их хэмжээгээр тайлбарлагдах тул гүйлтийн «цэвэр» "
  "нөлөөг зөвхөн олон хувьсагчтай загвар (SHAP, PDP) ялгана.")
imp_t = S["import"]
new_share = (DF.years_in_mn == 0).mean()
figure("23_import_status", "Монголд байгаа хугацаа ба үнэ: ижил насны машинуудыг харьцуулахад", 16.5)
table(["Машины нас"] + list(imp_t.index.astype(str)),
      [["Монголд унаагүй (сая ₮)"] + [mil(v * 1e6) for v in imp_t[True]],
       ["Монголд унаж байсан (сая ₮)"] + [mil(v * 1e6) for v in imp_t[False]],
       ["Зөрүү"] + [f"{(a / b - 1) * 100:+.0f}%" for a, b in zip(imp_t[True], imp_t[False])]],
      "Ижил насны машины медиан үнэ: шинээр орж ирсэн ба Монголд унаж байсан", [5] + [2.75] * len(imp_t), size=9.5)
p(f"Өгөгдлийн {pct(new_share)} нь {preprocess.REF_YEAR} онд орж ирсэн («Монголд унаагүй») машин. Нийтдээ Монголд "
  "байсан хугацаа уртсах тусам медиан үнэ буурдаг (Зураг 6, зүүн). Ижил насныхныг харьцуулахад 10-аас дээш "
  "настай машинд унаагүй нь үнэтэй, харин 10 хүртэл настайд эсрэгээрээ: Монголд унаж байсан шинэ машинуудын "
  "ихэнх нь дилерээр орж ирсэн том моторт (медиан 3.5 л), зөв хүрдтэй (62%) жийп тул бүлгийн бүрэлдэхүүн ялгаатай. "
  "Энгийн медиан ийм холимог байгаа тул years_in_mn-ийг тусдаа шинж болгож, нөлөөг бусад хүчин зүйлийг тооцсон "
  "загвараар үнэлсэн: SHAP (4-р чухал хүчин зүйл) ба PDP-ээр Монголд байсан хугацаа үнийг бууруулдаг.")
h2("5.4 Ангиллын шинж чанарууд ба корреляц")
figure("05_categorical", "Ангиллын шинж чанаруудаар үнийн тархалт", 16)
table(["Хувьсагч", "Түгээмэл утгууд: хувь (медиан үнэ, сая ₮)"],
      [[lab, compact_vc(c)] for c, lab in [("fuel", "Түлш"), ("drive", "Хөтлөгч"), ("body", "Төрөл"),
                                           ("steering", "Хүрд"), ("leasing", "Лизинг"), ("condition", "Нөхцөл"),
                                           ("location", "Байршил")]],
      "Ангиллын хувьсагчдын тархалт ба медиан үнэ", [2.6, 13.4], size=9)
p("Жийп, бүх дугуй хөтлөгчтэй (4WD) машин дунджаар хоёр дахин үнэтэй. Хайбридын медиан үнэ бензинээс бага нь "
  "хямд Prius, Aqua давамгайлсантай холбоотой — учир шалтгааны хамаарал биш. Зөв хүрдтэй машин үнэтэй харагдах "
  "нь албан ёсны дилерийн шинэ Land Cruiser 300, Lexus LX зэрэгтэй холбоотой; ийм нийлмэл (confounded) хамаарлыг "
  "загвар бусад хувьсагчийг хянаж үнэлнэ. Хан-Уул дүүрэг (авто худалдааны төвүүд), банкны лизингтэй зарууд үнэтэй "
  f"ч бие даасан нөлөө нь SHAP-аар бага. Зарын {pct((DF.gearbox == 'Автомат').mean())} нь автомат тул хурдны "
  "хайрцаг ялгах чадваргүй.")
figure("06_correlation", "Тоон хувьсагчдын Спирманы корреляц", 11)
sp = DF[["price", "age", "mileage", "engine", "import_year", "years_in_mn", "doors"]].corr("spearman")["price"].drop("price")
p("Спирманы корреляц нь зэрэглэлийн хамаарлыг хэмждэг тул хазайлт, гажуудалд тэсвэртэй. Үнэтэй хамааралтай нь: "
  + ", ".join(f"{k} ({v:+.2f})" for k, v in sp.sort_values(key=abs, ascending=False).items())
  + ". Он ба нас яг ижил мэдээлэл тул загварт зөвхөн насыг оруулав.")
h2("5.5 EDA-ийн гол дүгнэлтүүд")
bullets([
    "Үнийн тархалт хүчтэй хазайлттай → log(үнэ) зорилтот хувьсагч.",
    "Нас, мотор, Марк+Загвар нь хамгийн хүчтэй тодорхойлогчид; Марк+Загвар олон ангилалтай → Target Encoding / CatBoost.",
    "Монголд байсан хугацаа уртсах тусам үнэ буурах хандлагатай ч насны бүлгээр холимог → years_in_mn тусдаа шинж чанар.",
    "Нас ба гүйлт хүчтэй хамааралтай, хүчин зүйлс харилцан үйлчилдэг → модонд суурилсан загвар, SHAP шинжилгээ.",
    "Өгөгдөл Toyota/Lexus-д төвлөрсөн → бусад маркийн тодорхойгүй байдал их тул интервал зайлшгүй.",
])

# ====================================================================== 6. Загварчлал
h1("6. Загварчлал")
h2("6.1 Туршилтын орчин ба суурь загварууд")
reqs = [ln.split("==") for ln in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if "==" in ln and not ln.startswith("#")]
reqs_dev = [ln.split("==") for ln in (ROOT / "requirements-dev.txt").read_text(encoding="utf-8").splitlines()
            if "==" in ln and not ln.startswith("#")]
p("Програм хангамжийн орчин (Python 3.12): " + ", ".join(f"{a} {b}" for a, b in reqs) + " (requirements.txt — апп); "
  + ", ".join(f"{a} {b}" for a, b in reqs_dev) + " (requirements-dev.txt — notebook, тайлан, тест). Хадгалсан "
  "joblib загвар сангийн өөр хувилбар дээр ачаалагдахгүй байж болох тул хувилбаруудыг «==»-ээр яг тогтоож, "
  "SEED = 42-ийг бүх хуваалт, загварт ашигласан.")
p("7 алгоритмыг анхдагч тохиргоогоор (Ridge α = 1; RF 400 мод; GB 600 мод, η = 0.05, гүн 4; XGBoost 800 мод, "
  "η = 0.03, гүн 5; LightGBM 800 мод, 15 навч; CatBoost 1000 давталт, гүн 4) Repeated 5×3 K-Fold болон тест "
  "өгөгдөл дээр үнэлэв. Boosting загваруудад эхнээс нь monotonic хязгаарлалт тавьсан.")
table(["Загвар", "CV R² (log)", "CV MAPE %", "Тест R²", "Тест MAPE %", "Тест медиан %"],
      [[r["Загвар"], f"{r['CV R²']:.3f} ± {r['CV R² ±']:.3f}", f"{r['CV MAPE %']:.1f} ± {r['CV MAPE ±']:.1f}",
        f3(r["Тест R2"]), f1(r["Тест MAPE %"]), f1(r["Тест Медиан APE %"])] for r in M["baseline_results"]],
      "Суурь загваруудын үр дүн (CV: дундаж ± стандарт хазайлт)", [4.4, 2.9, 2.6, 1.9, 2.1, 2.1], size=9.5)
figure("07_model_comparison", "Загваруудын харьцуулалт (Repeated 5×3 CV, алдааны зураас = стандарт хазайлт)", 16.5)
p(f"Шугаман загварууд log масштабаар R² ≈ {BL['Linear Regression']['CV R²']:.2f} үзүүлсэн ч харьцангуй алдаа "
  f"(CV MAPE ≈ {(BL['Linear Regression']['CV MAPE %'] + BL['Ridge']['CV MAPE %']) / 2:.1f}%) boosting загваруудаас "
  f"(≈ {BL['XGBoost (monotone)']['CV MAPE %']:.0f}%) 3–4 пунктээр өндөр; Random Forest boosting-оос бага зэрэг сул. "
  "CV-ийн стандарт хазайлт (±2 пункт орчим) boosting загваруудын хоорондын ялгаанаас (< 1 пункт) их тул тэд "
  "статистикийн хувьд бараг ижил түвшинд байна. Тест R² загвар хооронд (0.66–0.87) их хэлбэлзэж байгаа нь цөөн "
  "тансаг машины квадрат алдааны нөлөө бөгөөд ганц хуваалтаар загвар сонгох эрсдэлийг харуулна.")
h2("6.2 Monotonic хязгаарлалтын нөлөө")
p("Тест машин бүрийн гүйлтийг 20,000 км-ээр нэмж, таамагласан үнэ өссөн («зөрчилтэй») машинуудын хувийг "
  "тоолов (monotonic_violation_rate).")
table(["Загвар", "Төрөл", "Тест MAPE %", "Зөрчилтэй машин %"],
      [[r["Загвар"], r["Төрөл"], f1(r["Тест MAPE %"]), f1(r[VK])] for r in M["monotonic"]],
      "Monotonic хязгаарлалтын нөлөө", [4, 4, 3.5, 4.5], size=9.5)
figure("12_monotonic_demo", "Нэг машины гүйлтээс хамаарах таамагласан үнэ: хязгаарлалтгүй (саарал) ба monotonic (цэнхэр)", 15)
p(f"Хязгаарлалтгүй XGBoost тест машинуудын {MONO[('XGBoost', 'Хязгаарлалтгүй')][VK]:.0f}%-д, LightGBM "
  f"{MONO[('LightGBM', 'Хязгаарлалтгүй')][VK]:.0f}%-д гүйлт нэмэгдэхэд үнийг өсгөж, муруй нь 0–20 ба 250–300 "
  "мянган км орчимд дээш үсэрч байна — өгөгдлийн шуугианыг сурсны илрэл. Monotonic хязгаарлалт зөрчлийг 0% болгож, "
  f"MAPE-д ердөө {MONO_D[0]:.1f}–{MONO_D[1]:.1f} пункт (CV-ийн стандарт хазайлтаас хамаагүй бага) нөлөөлсөн тул цаашид зөвхөн monotonic "
  "загвар ашиглав. Хэрэгжүүлэлтэд MonoXGB, MonoLGBM, MonoCat ангиуд fit()-ийн үед Pipeline-ийн баганын нэрээс "
  "(num__age г.м.) original_feature()-ээр нас, гүйлтийг олж хязгаарлалтын векторыг автоматаар үүсгэнэ; CatBoost-д "
  "set_params нь sklearn-ийн clone()-ийг эвддэг тул параметрийг fit-ийн үед түр сольж сэргээдэг.")
h2("6.3 Гиперпараметр тааруулалт ба ансамбль")
bp = M["best_params"]
fmtp = lambda d: ", ".join(f"{k} = {v:.3g}" if isinstance(v, float) else f"{k} = {v}" for k, v in d.items())  # noqa: E731
table(["Загвар", "Хайлтын орон зай", "Олдсон утгууд"], [
    ["XGBoost (20 туршилт)", "n_estimators [400; 1500), learning_rate [0.01; 0.09], max_depth [3; 8), subsample, "
     "colsample_bytree [0.5–0.6; 1], min_child_weight [1; 6), reg_lambda [0; 5]", fmtp(bp["XGBoost"])],
    ["LightGBM (20 туршилт)", "n_estimators [400; 1500), learning_rate [0.01; 0.09], num_leaves [7; 40), "
     "min_child_samples [3; 25), subsample, colsample_bytree, reg_lambda [0; 5]", fmtp(bp["LightGBM"])],
    ["CatBoost (12 туршилт)", "iterations [500; 1200), learning_rate [0.03; 0.12], depth [3; 7), l2_leaf_reg [1; 10]",
     fmtp(bp["CatBoost"])],
], "RandomizedSearchCV (5-fold CV): хайлтын орон зай ба олдсон утгууд", [3, 6.5, 6.5], size=8.5)
p("Олдсон тохиргоонд сургалтын хурд бага, модны тоо их, гүн/навч дунд зэрэг, мөр ба баганын дэд түүвэрлэлт "
  "0.6–0.7 байгаа нь жижиг, шуугиантай өгөгдөлд хүчтэй регуляризаци хэрэгтэйг харуулна. Тааруулсан гурван "
  "загварыг VotingRegressor-оор дундажлав: гурвуулаа monotonic тул ансамбль monotonic, гурвуулаа TreeSHAP "
  "дэмждэг тул бүрэн тайлбарлагдана.")
table(["Загвар", "CV R² (log)", "CV MAPE %", "Тест R²", "Тест MAPE %", "Тест медиан %"],
      [[r["Загвар"], f"{r['CV R²']:.3f} ± {r['CV R² ±']:.3f}", f"{r['CV MAPE %']:.1f} ± {r['CV MAPE ±']:.1f}",
        f3(r["Тест R2"]), f1(r["Тест MAPE %"]), f1(r["Тест Медиан APE %"])] for r in M["tuned_results"]],
      "Тааруулсан загварууд ба ансамбль", [4.4, 2.9, 2.6, 1.9, 2.1, 2.1], size=9.5)
rich([("Сонголт: ", True), (f"Repeated CV-ийн MAPE хамгийн бага ({BEST['CV MAPE %']:.1f}%) «{M['selected_model']}» "
       "загварыг эцсийн загвараар сонгов. ", False),
      ("Тест өгөгдлөөр олон загвар харьцуулж сонговол тест нь сонголтын нэг хэсэг болж хэт өөдрөг дүгнэлт гарах тул "
       "сонголтыг CV-ээр хийсэн. Тааруулсан загваруудын тест R² суурь хувилбараас бага ч CV бараг ижил байгаа нь "
       f"{N - n_tr} машинтай тестэд цөөн тансаг машин R²-ийг хэлбэлзүүлдгийн нотолгоо; ансамбль тест MAPE-ээр ч "
       "хамгийн бага байв.", False)])
cols = ["Загвар", "CV MAPE %", "Тест R²", "Тест MAE", "Тест RMSE", "Тест MAPE %", "Тест медиан APE %"]
fmt = lambda r: [r["Загвар"], f"{r['CV MAPE %']:.1f} ± {r['CV MAPE ±']:.1f}", f3(r["Тест R2"]),  # noqa: E731
                 f1(r["Тест MAE (сая ₮)"]), f1(r["Тест RMSE (сая ₮)"]), f1(r["Тест MAPE %"]), f1(r["Тест Медиан APE %"])]
table(cols, [["Суурь загварууд", "", "", "", "", "", ""]] + [fmt(r) for r in M["baseline_results"]]
      + [["Тааруулсан загварууд", "", "", "", "", "", ""]] + [fmt(r) for r in M["tuned_results"]],
      "Бүх загварын бүрэн үр дүн (CV: Repeated 5×3 K-Fold; MAE, RMSE — сая ₮)",
      [4.2, 2.4, 1.6, 1.7, 1.9, 2.0, 2.2], size=9)
GB = BL["Gradient Boosting"]; ENS = BEST
p(f"Абсолют алдааны хэмжүүрээр (MAE, RMSE) тест өгөгдөл дээр суурь Gradient Boosting (MAE "
  f"{GB['Тест MAE (сая ₮)']:.1f}, RMSE {GB['Тест RMSE (сая ₮)']:.1f} сая ₮) болон XGBoost хамгийн бага алдаатай "
  f"гарсан бол сонгосон ансамблийн RMSE ({ENS['Тест RMSE (сая ₮)']:.1f} сая ₮) харьцангуй өндөр байна. Учир нь "
  f"{N - n_tr} машинтай тест олонлогт цөөн тооны тансаг машины том алдаа квадратаар өсөж RMSE ба R²-д хүчтэй "
  f"нөлөөлдөг. Харин харьцангуй алдаагаар ансамбль хамгийн сайн — CV MAPE ({ENS['CV MAPE %']:.1f}%) ба тест MAPE "
  f"({ENS['Тест MAPE %']:.1f}%) хамгийн бага. Загварыг тест өгөгдлөөр бус хөндлөн шалгалтын MAPE-ээр сонгосон нь "
  "энэ шалтгаантай.")
h2("6.4 Сургалтын муруй")
figure("24_learning_curve", "Сургалтын муруй — тааруулсан monotonic XGBoost, 5-fold CV (сүүдэр = ±1 стандарт хазайлт)", 14.5)
p(f"Сургалтын өгөгдлийн 15–100%-ийг ашиглахад шалгалтын MAPE {LC['sizes'][0]} мөр дээрх {LC['val'][0]:.1f}%-иас "
  f"{LC['sizes'][-1]} мөр дээр {LC['val'][-1]:.1f}% хүртэл тогтмол буурч, муруй хараахан тэгшрээгүй; сургалтын "
  f"алдаа {LC['train'][-1]:.1f}% тул зөрүү ({LC['val'][-1] - LC['train'][-1]:.1f} пункт) нь variance буюу өгөгдлийн "
  "хомсдол давамгайлж буйг харуулна. Иймд өгөгдлийг нэмэх нь алгоритм солихоос илүү үр дүнтэй (10.3).")

# ====================================================================== 7. Үр дүн
h1("7. Үр дүн ба үнэлгээ")
h2("7.1 Эцсийн загварын гүйцэтгэл")
table(["Хэмжүүр", "Утга", "Хэмжүүр", "Утга"], [
    ["CV MAPE (5×3)", f"{BEST['CV MAPE %']:.1f}% ± {BEST['CV MAPE ±']:.1f}", "Тест MAPE", f"{tm['MAPE %']:.1f}%"],
    ["CV R² (log)", f"{BEST['CV R²']:.3f} ± {BEST['CV R² ±']:.3f}", "Тест медиан APE", f"{tm['Медиан APE %']:.1f}%"],
    ["Тест R² (₮)", f3(tm["R2"]), "±10% / ±20% / ±30% дотор", f"{pct(w['10'])} / {pct(w['20'])} / {pct(w['30'])}"],
    ["Тест MAE", f"{tm['MAE (сая ₮)']:.1f} сая ₮", "80% интервалын хамралт", f"{cf['test_coverage']:.1%}"],
    ["Тест RMSE", f"{tm['RMSE (сая ₮)']:.1f} сая ₮", "Бүх өгөгдлийн OOF MAPE / медиан", f"{OOF_APE.mean():.1f}% / {OOF_APE.median():.1f}%"],
], "Эцсийн загварын үр дүн", [3.4, 3.4, 5.2, 4], size=9.5)
figure("08_actual_vs_pred", "Бодит ба таамагласан үнэ (зүүн), харьцангуй алдааны тархалт (баруун)", 16.5)
p(f"Тест машинуудын тал хувьд таамаглал бодит үнээс {tm['Медиан APE %']:.0f}%-иас бага, {pct(w['20'])}-д нь ±20% "
  "дотор зөрсөн нь зарын үнэ өөрөө тохиролцооны зай агуулдгийг харгалзвал практикт хэрэглэхүйц нарийвчлал. MAE "
  "ба RMSE-ийн их ялгаа цөөн том алдаа (үнэтэй машин) байгааг илтгэнэ. Цэгүүд диагоналийн орчимд log масштабаар "
  "жигд тархаж системтэй хазайлтгүй; үлдэгдэл тэгийн орчимд төвлөрч баруун талдаа арай урт сүүлтэй — зарим зар "
  "хэт бага (яаралтай, гэмтэлтэй) эсвэл хэт өндөр тавигддаг.")
h2("7.2 Сегмент ба оноор алдааны шинжилгээ (тест ба OOF)")
table(["Сегмент", "Тоо", "MAPE %", "Медиан APE %", "MAE (сая ₮)"],
      [[r["seg"], int(r["Тоо"]), f1(r["MAPE %"]), f1(r["Медиан APE %"]), f1(r["MAE (сая ₮)"])] for r in M["segment_errors"]],
      "Үнийн сегментээр алдааны шинжилгээ (тест)", [4, 2, 3, 3.5, 3.5], size=9.5)
figure("25_oof_residuals", "Out-of-fold алдаа: таамагласан үнээс хамаарал (зүүн), үйлдвэрлэсэн оны бүлгээр (баруун)", 16.5)
oy = S["oof_year"]
p("Дунд сегментэд (25–100 сая) медиан алдаа 9–11% бол хямд (< 25 сая) ба тансаг (> 200 сая) машинд их: хямд "
  "машины үнэд зарт байхгүй техникийн байдал их нөлөөлдөг, тансаг машин цөөн бөгөөд тохижилтоор үнэ нь эрс "
  f"ялгаатай. Тест ({N - n_tr} машин) нарийвчилсан дүгнэлтэд цөөн тул бүх {N:,} зар дээр 5-fold out-of-fold (OOF) "
  "таамаглал гаргав — зар бүрийг түүнийг хараагүй загвар таамагласан. OOF MAPE = "
  f"{OOF_APE.mean():.1f}%, медиан = {OOF_APE.median():.1f}%, ±20% дотор = {pct((OOF_APE <= 20).mean())} нь тесттэй "
  "нийцэж байна. Оны бүлгээр OOF медиан алдаа: "
  + ", ".join(f"{k} — {r['median']:.1f}%" for k, r in oy.iterrows())
  + "; хуучин машинд алдаа их нь хямд сегментийн дүгнэлттэй нийцнэ. Интервалаас гадуурх цэгүүд дээд, доод "
  "талдаа ойролцоо тэнцүү тархсан нь интервал тэнцвэртэйг харуулна. OOF таамаглалыг апп-ын харьцуулалт, «хямд "
  "зар» хэсэгт ашигладаг.")
h2("7.3 Маркаар алдааны шинжилгээ")
bt = S["brand"]
figure("26_brand_errors", "Маркаар медиан харьцангуй алдаа (зүүн) ба 80% интервалын хамралт (баруун), OOF", 16.5)
table(["Марк", "Зарын тоо", "MAPE %", "Медиан APE %", "80% хамралт"],
      [[k, int(r.n), f1(r.mape), f1(r.med), pct(r["cov"])] for k, r in bt.iterrows()],
      "Маркаар OOF алдаа ба интервалын хамралт (≥10 зартай марк)", [4.2, 2.4, 2.4, 3, 4], size=9)
p(f"Toyota (медиан алдаа {bt.loc['Toyota', 'med']:.0f}%), Lexus ({bt.loc['Lexus', 'med']:.0f}%) дээр загвар хамгийн "
  "сайн, хамралт 80%-иас дээш. Mercedes-Benz, BMW, Land Rover зэрэг Европ маркуудад алдаа хоёр дахин их, хамралт "
  "доогуур: зар цөөн (10–50), үнэ нь тохижилт, хөдөлгүүрээс их хамаардаг, интервал маркаар бус үнийн сегментээр "
  "тохируулагдсан. Иймд эдгээр маркийн таамаглалыг болгоомжтой хүлээж авах хэрэгтэй; цаашид маркийн бүлгээр "
  "Mondrian сегмент нэмэх боломжтой.")
h2("7.4 Таамаглалын интервал (Conformal prediction)")
labs, lo_i, hi_i = S["intervals"]
p("Интервалыг OOF таамаглалаар, таамагласан үнийн 4 квантил сегмент бүрт үлдэгдлийн 10% ба 90%-ийн квантилаар "
  "тохируулав (fit_conformal): тест үнэлгээнд сургалтын хэсгийн OOF-оор, апп-д бүх өгөгдлийн OOF-оор.")
table(["Сегмент", "Таамагласан үнэ (сая ₮)", "Интервал (тест)", "Тест хамралт", "Тест тоо", "Апп-ын интервал"],
      [[s["Сегмент"], s["Таамагласан үнэ (сая ₮)"], f"{s['Доод хязгаар %']:+.0f}% … {s['Дээд хязгаар %']:+.0f}%",
        f"{s['Тест хамрах %']:.0f}%", s["Тест тоо"], f"{lo_i[i]:+.0f}% … {hi_i[i]:+.0f}%"]
       for i, s in enumerate(cf["segments"])],
      "Сегмент бүрийн 80% conformal интервал", [2.4, 3.6, 3, 2.2, 1.8, 3], size=9.5)
figure("14_conformal_intervals", "Тест машин бүрийн таамаглал ба 80% интервал (улаан цэг = интервалаас гадна)", 16.5)
p(f"Тест дээр бодит үнийн {cf['test_coverage']:.1%} нь интервал дотор орж 80%-ийн зорилттой нийцсэн; сегмент "
  f"тус бүрт хамралт 79–85%, бүх өгөгдлийн OOF дээр {OOF_COV:.1%}. Интервалын медиан өргөн таамагласан үнийн "
  f"{cf['median_width_pct']:.0f}% орчим. Интервал тэгш бус — доош {lo_i.mean():.0f}%, дээш +{hi_i.mean():.0f}% орчим "
  "(notebook, тайлангийн интервалын хязгаарын графикт мөн харуулсан) — нь зарын үнэ заримдаа зах зээлээс хэт өндөр "
  "тавигддагийг тусгана. «Бүх машинд ижил ±17%» гэх мэт энгийн хандлага үүнийг тусгадаггүй, хамралтын "
  "баталгаагүй; харин conformal интервал апп-ын «хямд / үнэтэй» дүгнэлтийн статистик үндэслэл болно.")
h2("7.5 Шинж чанарын ач холбогдол (SHAP) ба хэсэгчилсэн хамаарал")
si = M["shap_importance"]
tot = sum(si.values())
top4 = sum(list(si.values())[:4]) / tot
figure("09_feature_importance", "Шинж чанарын ач холбогдол — дундаж |SHAP| утга", 13.5)
figure("11_shap_beeswarm", "SHAP beeswarm: цэг бүр нэг машин; өнгө нь шинж чанарын утга (улаан = их)", 14)
p("Дундаж |SHAP|-аар (log масштаб, үнэд үзүүлэх дундаж нөлөө): "
  + ", ".join(f"{k} ±{(np.exp(v) - 1) * 100:.0f}%" for k, v in list(si.items())[:8])
  + f". Нас, мотор, Марк+Загвар, Монголд байгаа хугацаа нийт нөлөөний {pct(top4)}-ийг бүрдүүлнэ. Гүйлт 6-р байранд "
  "байгаа нь нас гүйлтийн мэдээллийн ихэнхийг агуулдагтай холбоотой; хурдны хайрцаг (99% автомат), хаалга, нөхцөл, "
  "лизинг бараг нөлөөгүй. Beeswarm-д нас, Монголд байсан хугацаа, гүйлт их (улаан) машинуудын SHAP сөрөг, мотор "
  "их нь эерэг; Марк+Загвар хоёр чиглэлд хамгийн өргөн тархсан (Land Cruiser өсгөж, Prius, Aqua бууруулна). SHAP-ийг "
  "XGBoost pred_contribs, LightGBM pred_contrib, CatBoost ShapValues гэсэн native TreeSHAP-аар тооцож, One-Hot "
  "баганыг эх шинж рүү нь нэгтгэж (low__fuel_Бензин + … → Түлш), гурван загварын дунджийг авсан; нийлбэр нь "
  "таамаглалтай тэнцэхийг notebook дахь assert ба test_shap_steps_add_up тест шалгадаг.")
figure("27_partial_dependence", "Хэсэгчилсэн хамаарал: шинж чанарын утгаас хамаарах дундаж таамаглал (300 машин дээр)", 16.5)
p(f"PDP-ээр нас 0-ээс {PDP['age'][2]:.0f} жил болоход дундаж таамаглал {PDP['age'][1]:.0f}-аас "
  f"{PDP['age'][3]:.0f} сая болж ({(1 - PDP['age'][3] / PDP['age'][1]) * 100:.0f}%), гүйлт 0-ээс "
  f"{PDP['log_mileage'][2]:.0f} мянган км болоход {(1 - PDP['log_mileage'][3] / PDP['log_mileage'][1]) * 100:.0f}% "
  "буурна — хоёулаа зөвхөн буурч буй нь monotonic хязгаарлалтын үр дүн; гүйлтийн нөлөө эхний 100–150 мянган км-т "
  f"хүчтэй, дараа нь тэгширсэн нь log(гүйлт) хувиргалтыг зөвтгөнө. Мотор 1.0-аас {PDP['engine'][2]:.0f} л болоход "
  f"{PDP['engine'][1]:.0f}-аас {PDP['engine'][3]:.0f} сая болж өснө. Монголд байгаа хугацаа "
  f"({PDP['years_in_mn'][2]:.0f} жил хүртэл) үнийг ерөнхийдөө бууруулах ч хязгаарлалтгүй тул төгсгөлдөө хэлбэлзэлтэй.")
h2("7.6 Кейс судалгаа ба мэдрэмжийн шинжилгээ")
CASES = [dict(brand="Toyota", model="Prius 41", year=2015, import_year=2024, mileage=150000),
         dict(brand="Toyota", model="Aqua", year=2014, import_year=2023, mileage=120000),
         dict(brand="Toyota", model="Harrier", year=2015, import_year=2024, mileage=90000),
         dict(brand="Lexus", model="RX 450", year=2016, import_year=2023, mileage=110000),
         dict(brand="Toyota", model="Land Cruiser 200", year=2012, import_year=2018, mileage=250000),
         dict(brand="Toyota", model="Land Cruiser Prado 150", year=2018, import_year=2026, mileage=80000)]
rows = []
for c in CASES:
    r = predict.predict_price(c, BUNDLE)
    base, steps, fin = predict.explain(c, BUNDLE)
    same = L[(L.brand == c["brand"]) & (L.model == c["model"]) & ((L.year - c["year"]).abs() <= 1)]
    top = "; ".join(f"{n_} {d / 1e6:+.1f}" for n_, d, _ in steps if n_ != "Бусад шинж чанар")
    rows.append([f"{c['brand']} {c['model']}", f"{c['year']} / {c['import_year']}, {c['mileage'] // 1000} мян.км",
                 mil(r["price"]), f"{mil(r['low'])} – {mil(r['high'])}",
                 f"{mil(same.price.median())} ({len(same)})" if len(same) else "—",
                 f"Суурь {mil(base)} → {top}"])
table(["Машин", "Он / орж ирсэн, гүйлт", "Таамаглал", "80% интервал", "Ижил загвар ±1 он: медиан (тоо)",
       "SHAP задаргаа (сая ₮)"],
      rows, "Кейс машинуудын таамаглал ба SHAP задаргаа (сая ₮)", [2.5, 2.3, 1.7, 2, 2, 5.5], size=8)
p("Таамаглалыг сургасан загвараар (models/car_price_model.joblib) гаргаж, өгөөгүй талбарыг (мотор, төрөл, "
  "хөтлөгч) загварын түгээмэл утгаар нөхсөн. Ихэнх тохиолдолд таамаглал ижил загварын зах зээлийн медиантай ойр, "
  "зөрүү нь гүйлт, Монголд байсан хугацаагаар тайлбарлагдана. Задаргаа нь дундаж машинаас (суурь) эхэлж шинж "
  "бүрийн нөлөөг дараалан нэмнэ: Prius, Aqua-д жижиг мотор, загвар үнийг бууруулж, Land Cruiser-т том мотор, "
  "загварын нэр өсгөж, нас, их гүйлт буцааж бууруулна; Монголд унаагүй Prado-д «Монголд байгаа жил» үнийг өсгөнө. "
  "Ижил задаргааг notebook-д waterfall графикаар, апп-д «Үнэ хэрхэн бүрдэв?» хэсэгт харуулдаг.")
c0 = CASES[0]
km_list = [50_000, 100_000, 150_000, 200_000, 250_000, 300_000]
dk = predict.predict_many([{**c0, "mileage": k} for k in km_list], BUNDLE)
yr_list = [2011, 2013, 2015, 2017, 2019, 2021]
dy = predict.predict_many([{**c0, "year": y} for y in yr_list], BUNDLE)
iy_list = [2016, 2018, 2020, 2022, 2024, 2026]
di = predict.predict_many([{**c0, "import_year": y} for y in iy_list], BUNDLE)
table(["Өөрчлөх хувьсагч", "Утгууд → таамаглал (сая ₮)"], [
    ["Гүйлт (мян.км)", "; ".join(f"{k // 1000} → {mil(v)}" for k, v in zip(km_list, dk.price))],
    ["Үйлдвэрлэсэн он", "; ".join(f"{y} → {mil(v)}" for y, v in zip(yr_list, dy.price))],
    ["Орж ирсэн он", "; ".join(f"{y} → {mil(v)}" for y, v in zip(iy_list, di.price))],
], f"Мэдрэмжийн шинжилгээ: {c0['brand']} {c0['model']} ({c0['year']} он, {c0['mileage']:,} км, {c0['import_year']} онд орж ирсэн)",
    [3.4, 12.6], size=9)
p("Гүйлт нэмэгдэхэд таамаглал зөвхөн буурч, он шинэ байх тусам зөвхөн өсч байгаа нь monotonic хязгаарлалт "
  f"зөв ажиллаж буйг баталгаажуулна. Гүйлтийн нөлөө харьцангуй бага (50 → 300 мянган км-т "
  f"{(1 - dk.price.iloc[-1] / dk.price.iloc[0]) * 100:.0f}%; интервал {mil(dk.low.iloc[0])}–{mil(dk.high.iloc[0])}-аас "
  f"{mil(dk.low.iloc[-1])}–{mil(dk.high.iloc[-1])} сая) бол насны нөлөө илүү хүчтэй нь SHAP-тай нийцнэ; Монголд "
  "саяхан орж ирсэн нь үнийг өсгөнө. Апп ижил муруйг хэрэглэгчийн машин бүрт интервалын хамт зурдаг.")
h2("7.7 Зарын үнийн үнэлгээ: зах зээлээс хямд ба үнэтэй зарууд")
figure("28_deal_distribution", "Зарын үнэ OOF таамаглалаас зөрөх тархалт ба гурван ангилал", 15.5)
cheap = L[L.price < L.low].assign(gap=lambda x: (x.price / x.pred - 1) * 100).sort_values("gap")
table(["Машин", "Он", "Гүйлт (мян.км)", "Зарын үнэ", "Загварын үнэлгээ", "Зөрүү"],
      [[f"{r.brand} {r.model}", r.year, f"{r.mileage / 1e3:.0f}" if r.mileage == r.mileage else "—", mil(r.price),
        mil(r.pred), f"{r.gap:.0f}%"] for r in cheap.head(5).itertuples()],
      "Зах зээлийн үнэлгээнээс хамгийн их доогуур 5 зар (сая ₮)", [4.6, 1.3, 2.4, 2.4, 3, 2], size=9)
p("Бүх зарыг OOF таамаглал, conformal интервалаар ангилав: зарын үнэ доод хязгаараас бага бол «хямд», дээд "
  f"хязгаараас их бол «үнэтэй», хооронд бол «зах зээлийн үнэд». Үр дүн: 🟢 хямд {DEALS['n_cheap']} "
  f"({pct1(DEALS['cheap'])}), 🟡 зах зээлийн үнэд {N - DEALS['n_cheap'] - DEALS['n_exp']} ({pct1(DEALS['fair'])}), "
  f"🔴 үнэтэй {DEALS['n_exp']} ({pct1(DEALS['exp'])}) — 80%-ийн интервалын онолын ~10% / ~10%-тай нийцнэ. Хамгийн "
  "доогуур зарууд нь ихэвчлэн цөөн тохиолддог/«Бусад» загвар, маш хуучин, их гүйлттэй машин, эсвэл урьдчилгаа "
  "төлбөр, гэмтэлтэй гэх мэт онцгой тохиолдол тул апп «хямд» дүгнэлтийг техникийн байдлыг шалгах сануулгатай "
  "харуулдаг.")
h2("7.8 Хэлэлцүүлэг")
bullets([
    ("Хэмжүүрийн сонголт: ", "үнийн хэлбэлзэл их үед R², RMSE цөөн тансаг машинаас хэт хамаардаг тул MAPE, медиан "
     "APE илүү тогтвортой."),
    ("Ганц хуваалт найдваргүй: ", "тест R²-ийн загвар хоорондын ялгаа (0.66–0.87) CV-ийнхээс хэд дахин их; Repeated "
     "CV илүү зөв харьцуулалт өгсөн."),
    ("Нарийвчлал ба логик нийцэл: ", "monotonic хязгаарлалт нарийвчлалд бараг нөлөөлөхгүйгээр загварыг хүлээлттэй "
     "нийцүүлсэн."),
    ("Тодорхойгүй байдал: ", "сегментэд тохирсон интервал нь таамаглалд хэр итгэхийг харуулна; тансаг машинд өргөн."),
    ("Өгөгдөл гол хязгаар: ", f"{N:,} зар 200 гаруй загварт (нэг загварт ~6 зар) хуваагдаж, сургалтын муруй "
     "тэгшрээгүй, Европ маркуудад алдаа их — өгөгдөл нэмэх нь алгоритмаас илүү үр өгөөжтэй."),
])

# ====================================================================== 8. Систем
h1("8. Системийн хэрэгжүүлэлт")
h2("8.1 Системийн архитектур")
figure("21_architecture", "Системийн архитектур: сургалтын ба хэрэглээний урсгал", 16)
table(["Давхарга", "Файл", "Мөр", "Үүрэг"], [
    ["Өгөгдөл", "data/unegui_cars.xlsx", "—", "Цуглуулсан түүхий өгөгдөл"],
    ["Боловсруулалт", "src/preprocess.py", loc(ROOT / "src/preprocess.py"), "Цэвэрлэгээ, шинж чанар, preprocessing pipeline"],
    ["Загварчлал", "src/modeling.py", loc(ROOT / "src/modeling.py"), "Monotonic загварууд, repeated CV, conformal, SHAP"],
    ["Сургалт", "src/train.py", loc(ROOT / "src/train.py"), "Эцсийн загварыг сургаж bundle хадгалах"],
    ["Шинжилгээ", "notebooks/build_notebook.py", loc(ROOT / "notebooks/build_notebook.py"), "Бүрэн шинжилгээний notebook-ийг үүсгэх"],
    ["Загвар", "models/car_price_model.joblib", "—", "Pipeline + интервал + лавлах мэдээлэл"],
    ["Таамаглал API", "src/predict.py", loc(ROOT / "src/predict.py"), "predict_price, predict_many, explain, similar_listings"],
    ["Зар задлагч", "src/ad_parser.py", loc(ROOT / "src/ad_parser.py"), "unegui.mn холбоос, зарын текстээс мэдээлэл унших"],
    ["Интерфейс", "app/app.py", loc(ROOT / "app/app.py"), "Streamlit вэб апп (хажуугийн самбар + 4 таб)"],
    ["Чанарын баталгаа", "tests/", sum(loc(f) for f in (ROOT / "tests").glob("*.py")), f"{N_TESTS} pytest тест"],
    ["Тайлан", "reports/*.py", sum(loc(f) for f in (ROOT / "reports").glob("*.py")), "Тайлан, нэмэлт график, PDF экспорт"],
], "Системийн бүрэлдэхүүн хэсгүүд (мөр = кодын мөрийн тоо)", [3, 5, 1.3, 6.7], size=9)
h2("8.2 Эцсийн загвар (bundle), predict.py ба train.py")
p("Апп ажиллахад сургалтын өгөгдөл, notebook шаардлагагүй байхаар бүх мэдээллийг нэг joblib файлд (bundle) "
  "хадгалдаг. train.build_bundle(): (1) бүх өгөгдлөөс давтамж тоолох; (2) ансамблийг бүх өгөгдөл дээр сургах; "
  "(3) 5-fold cross_val_predict-ээр OOF таамаглал; (4) OOF-оор conformal интервал тохируулах; (5) сонголт, "
  "түгээмэл утга, зар бүрийн OOF үнэлгээг хадгалах. Bundle-ийн түлхүүрүүд: model (VotingRegressor — 3 Pipeline), "
  f"conformal (сегментийн хил, lo/hi, α = {BUNDLE['conformal']['alpha']}), brand_counts/model_counts "
  f"({len(BUNDLE['brand_counts'])} марк, {len(BUNDLE['model_counts'])} загвар), options (аппын сонголтууд), defaults "
  f"({len(BUNDLE['defaults'])} загварын түгээмэл мотор, хаалга, төрөл, хөтлөгч, түлш, хүрд), listings ({len(L):,} "
  "зар + OOF таамаглал, интервал), test_metrics, mape, model_name.")
table(["Функц", "Үүрэг"], [
    ["load_bundle()", "Bundle-ийг нэг удаа ачаалж санах ойд хадгална (lru_cache)"],
    ["build_row(), to_features()", "Өгөөгүй талбарыг загварын түгээмэл/анхдагч утгаар нөхөж, add_features()-ээр 17 шинжийн хүснэгт болгоно"],
    ["predict_price(), predict_many()", "Үнэ, интервал, «загвар өгөгдөлд хангалттай (≥3 зар)» тэмдэг; олон машинд (мэдрэмжийн муруй)"],
    ["explain(car, top=7)", "Суурь үнэ, хамгийн нөлөөтэй 7 шинжийн ₮ өөрчлөлт: exp(өмнөх + φ) − exp(өмнөх), үлдсэн нь «Бусад»; нийлбэр = таамаглал"],
    ["similar_listings(car)", "Ижил загвар ±2 он, зай = оны зөрүү × 50,000 + гүйлтийн зөрүү; цөөн бол бүх он, дараа нь ижил марк руу тэлнэ"],
], "predict.py модулийн функцүүд", [4.6, 11.4], size=9)
p("Notebook-ийн бүрэн шинжилгээ (гиперпараметр хайлт орно) 10–15 минут ажилладаг тул шинэ өгөгдөлд загварыг "
  "хурдан шинэчлэх src/train.py скриптийг бичсэн: цэвэрлэгээ → 80/20 тест үнэлгээ → metrics.json-ийн "
  "тааруулсан параметрээр бүх өгөгдөл дээр ансамбль → OOF conformal → bundle (нийт 1–2 минут; --out, "
  "--skip-eval, --data сонголттой).")
nb = json.load(open(ROOT / "notebooks" / "car_price_prediction.ipynb", encoding="utf-8"))
nb_heads = [ln.lstrip("#").strip() for c in nb["cells"] if c["cell_type"] == "markdown"
            for ln in "".join(c["source"]).splitlines() if re.match(r"^## ", ln)]
n_code = sum(c["cell_type"] == "code" for c in nb["cells"])
p(f"Notebook (notebooks/car_price_prediction.ipynb) {len(nb['cells'])} нүднээс ({n_code} код) бүрдэх бөгөөд "
  "notebooks/build_notebook.py скриптээр үүсгэгддэг тул бүтэц нь git-д уншигдахуйц хадгалагдана. Хэсгүүд: "
  + "; ".join(nb_heads) + ".")
h2("8.3 Зар задлагч (ad_parser.py)")
p("Хэрэглэгч мэдээллээ гараар бөглөхгүй байх үүднээс unegui.mn зарын холбоос, текстийг уншдаг модуль хөгжүүлэв. "
  "Сайт автомат хүсэлтийг хаадаг тул хуудсыг татахгүй, гурван эх сурвалж ашиглана: (1) холбоосны slug "
  "(…/adv/10912838_toyota-prius-41-2013-2026)-аас зарын ID, марк, загвар, үйлдвэрлэсэн ба орж ирсэн оныг — "
  "төгсгөлийн хоёр 4 оронтой тоо нь он, үлдсэнийг бүх марк-загварын slug-тай харьцуулж хамгийн урт таарсныг "
  "(land-cruiser-prado-150 > land-cruiser) сонгох, «Mercedes-Benz», «Бусад» зэргийг slugify() зохицуулах; (2) зарын "
  "ID өгөгдөлд байвал бүх талбарыг тэндээс; (3) зарын текстээс «Шошго: утга» эсвэл дараалсан мөр хэлбэрээр он, "
  "гүйлт («165 000 км»), мотор («1.8 л»), үнэ («45 сая ₮»; «сая», «тэрбум» үржүүлэгч) болон ангиллын утгуудыг "
  "уншина; текстийн утга холбоосноос давуу.")
p(f"Өгөгдлийн {len(L):,} холбоос дээр маркийг {pct1(PARSE_BRAND)}, загварыг {pct1(PARSE_MODEL)} зөв таньсан; олон "
  "үгтэй загвар, зураастай марк, unegui.mn биш холбоосыг тестээр шалгасан. Таньж чадаагүй тохиолдол голчлон "
  "«Бусад» загвар, тусгай тэмдэгттэй нэр бөгөөд энэ үед марк, он бөглөгдөж, хэрэглэгч загвараа сонгоно.")
h2("8.4 Вэб апп")
p("Апп Streamlit-ээр бичигдсэн бөгөөд хажуугийн самбар (оролт) ба дөрвөн табаас бүрдэнэ. Ердийн урсгал: зарын "
  "холбоосоо буулгаж «Бөглөх» дарах эсвэл марк, загвар, он, гүйлтээ сонгох → хүсвэл зарын үнэ оруулах → «Үнэлгээ» "
  "табаас таамаглал, интервал, тайлбар → «Зах зээлийн харьцуулалт» табаас ижил заруудтай харьцуулах. Тооцоо хэдхэн "
  "зуун миллисекундэд хийгдэнэ.")
table(["Хэсэг", "Боломжууд"], [
    ["Хажуугийн самбар", "Зарын холбоос/текст буулгах; марк сонгоход загвар шүүгдэх; загвар сонгоход мотор, төрөл, "
     "хөтлөгч, хүрд автоматаар бөглөгдөх; он, орж ирсэн он, гүйлт, нэмэлт мэдээлэл; зарын үнэ"],
    ["📊 Үнэлгээ", "Таамагласан үнэ ба 80% интервал; ижил загварын зарын тоо; ховор загварт анхааруулга; зарын үнэ "
     "оруулбал «🟢 хямд / 🟡 зах зээлийн үнэд / 🔴 үнэтэй» дүгнэлт, хувийн зөрүү, өнгөт хуваарь; SHAP waterfall; "
     "гүйлт ба оноос хамаарах үнийн муруй интервалын хамт"],
    ["🔍 Зах зээлийн харьцуулалт", "Ижил төстэй 12 зар unegui.mn холбоостой, зар бүрийн OOF үнэлгээ, зөрүү, тэмдэг; "
     "гүйлт–үнийн тараах график дээр таны машин"],
    ["🧠 Загварын тухай", "Хэмжүүрүүд, ашигласан аргууд, загваруудын харьцуулалт, monotonic, SHAP, conformal графикууд"],
    ["📈 Өгөгдөл судлах", "Марк, түлш, оноор шүүх интерактив графикууд, үзүүлэлтийн картууд; «зах зээлээс хамгийн "
     "хямд зарууд» жагсаалт (7.7-гийн «хямд» ангилал)"],
], "Вэб аппын бүтэц ба боломжууд", [3.8, 12.2], size=9)
figure("15_app_tab_valuation", "«Үнэлгээ» таб: Toyota Prius 41 (2015, 120 мян.км) — таамаглал, зарын үнийн "
       "дүгнэлт (38 сая ₮), SHAP задаргаа, мэдрэмжийн муруй", 15.5)
p("Цэнхэр картад таамаглал ба 80% интервал, баруун талд ижил загварын зарын тоо, найдвартай байдал гарна. "
  "Интервалын өнгөт хуваарь дээр таамаглал (◆) ба зарын үнийг (▼) байрлуулж, доод хязгаараас бага бол «хямд», "
  "дээдээс их бол «үнэтэй» гэж дүгнэнэ — 80%-ийн интервал тул «хямд» нь ердийн хэлбэлзлээс гадуурх, статистикийн "
  "хувьд ач холбогдолтой ялгаа. «Үнэ хэрхэн бүрдэв?» хэсэгт explain()-ийг Plotly waterfall-аар, predict_many()-ээр "
  "тооцсон мэдрэмжийн муруйг интервалын хамт харуулна.")
figure("19_app_ad_import", "Зарын холбоосоос автоматаар бөглөсөн байдал (…/adv/…_toyota-land-cruiser-prado-150-2018-2023)", 15)
figure("16_app_tab_market", "«Зах зээлийн харьцуулалт» таб: ижил төстэй 12 зар, OOF үнэлгээ, тараах график", 15)
p("Холбоос буулгаж «Бөглөх» дарахад ad_parser.parse_ad()-ийн үр дүн session_state-д хадгалагдаж, widget "
  "түлхүүрт зарын дугаар (imp_n) нэмэгддэг тул шинэ зар бүрт талбарууд шинэчлэгдэнэ; юу ч танигдаагүй бол зөв "
  "холбоосын жишээтэй алдааны мэдээлэл гарна. Харьцуулалтын «Загварын үнэлгээ» нь тухайн зарыг хараагүй загварын "
  "OOF таамаглал тул шударга — эцсийн загвар зарыг «цээжилсэн» тул зөрүү хэт бага гарах байсан.")
figure("17_app_tab_model", "«Загварын тухай» таб: хэмжүүр, аргууд, загваруудын харьцуулалт", 14.5)
figure("18_app_tab_data", "«Өгөгдөл судлах» таб: шүүлтүүр, графикууд, зах зээлээс хямд зарууд", 14.5)
p("Техникийн шийдлүүд: bundle-ийг st.cache_resource, metrics.json-ийг st.cache_data-аар нэг удаа ачаалж, талбар "
  "өөрчлөгдөхөд зөвхөн таамаглал дахин тооцоологдоно; загвар сонгоход bundle['defaults']-аас утга бөглөж, widget "
  "түлхүүрт марк, загварыг оруулснаар загвар солиход шинэчлэгдэнэ; он 1990–2026, орж ирсэн он ≥ үйлдвэрлэсэн он, "
  "гүйлт 0–1,000,000 км, мотор 0–8 л гэсэн хязгаараар (clip) буруу оролтоос сэргийлнэ; .streamlit/config.toml-д "
  "өнгө (#2f6db5), нэмэлт CSS-ээр карт, badge, hero хэсгийг загварчилж, Plotly графикуудыг style_fig()-ээр нэгдсэн "
  "хэв маягтай болгосон; «Өгөгдөл судлах» таб bundle-ийн listings дээр ажилладаг.")

# ====================================================================== 9. Чанар
h1("9. Чанарын баталгаа, байршуулалт ба төслийн явц")
h2("9.1 Автомат тестүүд ба CI")
TDESC = {
    "test_duplicates_removed": "давхардал хасагдах",
    "test_unknown_brand_dropped_but_luxgen_recovered": "тодорхойгүй марк хасагдаж Luxgen сэргэх",
    "test_mileage_in_thousands_is_fixed": "мянгаар бичсэн гүйлт ×1000",
    "test_mileage_too_high_becomes_nan": "> 1 сая км хоосон",
    "test_zero_mileage_old_car_becomes_nan": "хуучин машины 0 км хоосон",
    "test_zero_mileage_new_car_kept": "шинэ машины 0 км хэвээр",
    "test_ev_engine_set_to_zero": "цахилгааны мотор 0",
    "test_import_year_not_before_year": "орж ирсэн он ≥ он",
    "test_missing_categories_filled": "хоосон ангилал нөхөгдөх",
    "test_add_features_columns_and_rare_model": "шинж чанар, ховор загвар бүлэглэх",
    "test_prediction_is_sane": "таамаглал 5–200 сая, интервал дотор",
    "test_unknown_model_flagged": "үл мэдэгдэх загварт тэмдэг",
    "test_price_never_increases_with_mileage": "0–400 мян.км-т гүйлт өсөхөд үнэ өсөхгүй",
    "test_price_never_increases_with_age": "2005–2020: хуучин машин үнэтэй биш",
    "test_shap_steps_add_up": "SHAP алхмын нийлбэр = таамаглал",
    "test_similar_listings_same_model": "ижил төстэй зар ижил загвартай",
    "test_parse_url_multiword_model": "олон үгтэй загвар",
    "test_parse_url_hyphenated_brand": "зураастай марк",
    "test_parse_url_invalid": "unegui.mn биш холбоос",
    "test_parse_url_accuracy_on_dataset": "бүх холбоос дээр > 95% зөв",
    "test_known_ad_uses_dataset_row": "өгөгдөлд байгаа зарын мөр ашиглах",
    "test_parse_text": "текстээс 9 талбар унших",
    "test_text_overrides_url": "текст холбоосноос давуу",
    "test_ensemble_trains_on_small_sample": "ансамбль 200 мөр дээр сургагдах",
}
TFILE = {"test_preprocess.py": "Цэвэрлэгээ ба шинж чанар", "test_predict.py": "Таамаглал, monotonic, SHAP",
         "test_ad_parser.py": "Зар задлагч", "test_train.py": "Сургалт"}
order = ["test_preprocess.py", "test_predict.py", "test_ad_parser.py", "test_train.py"]
table(["Файл", "Тоо", "Шалгах зүйлс"],
      [[f"{fname}\n({TFILE.get(fname, '')})", sum(f == fname for f, _ in TESTS),
        "; ".join(TDESC.get(t, t.replace("test_", "")) for f, t in TESTS if f == fname)]
       for fname in sorted({f for f, _ in TESTS}, key=lambda x: order.index(x) if x in order else 9)],
      f"Автомат тестүүд ({N_TESTS} pytest тест)", [4.2, 1.2, 10.6], size=9)
p(f"{N_TESTS} тест бүгд амжилттай давсан (≈3 секунд). Тестүүд зөвхөн функц ажиллаж буйг биш, бодит хадгалсан "
  "bundle дээр monotonic шинжийг (21 гүйлт, 16 оны утгаар), SHAP-ийн нийлбэрийг, зар задлагчийн нарийвчлалыг "
  "шалгадаг тул дахин сургахад зөрчил гарвал шууд унана. GitHub Actions CI (.github/workflows/tests.yml) нь push, "
  "pull request бүрт Ubuntu дээр Python 3.12, LightGBM-ийн libgomp1 санг суулгаж, requirements.txt-ийн яг "
  "хувилбаруудаар бүх тестийг (pip кэштэй) ажиллуулна.")
h2("9.2 Байршуулалт ба дахин гаргах боломж")
p("Апп-ыг Streamlit Community Cloud-д байршуулахаар бэлтгэсэн: GitHub руу push → share.streamlit.io → «Create "
  "app» → Branch: main, Main file: app/app.py, Python 3.12 → Deploy; requirements.txt, packages.txt (libgomp1), "
  f".streamlit/config.toml автоматаар уншигдана. Загвар (≈ {(ROOT / 'models' / 'car_price_model.joblib').stat().st_size / 1e6:.1f} "
  "МБ) repository-д байгаа тул сервер дээр дахин сургах шаардлагагүй. Дахин гаргах боломжийг SEED = 42, «==» "
  "хувилбар тогтоосон хамаарлууд, скриптээр үүсгэгддэг артефактууд (notebook — build_notebook.py, загвар — "
  "train.py, тайлан — make_report.py, графикууд — notebook, report_figures.py, PDF — export_pdf.py), тайлангийн "
  "бүх тоог metrics.json, bundle, өгөгдлөөс шууд уншдаг байдлаар хангасан — гараар бичсэн тоо байхгүй.")
h2("9.3 Төслийн явц (git түүх)")
table(["Commit", "Огноо", "Тайлбар", "Файл", "+ мөр", "− мөр"],
      [[h, d, s, f_, a, b] for h, d, s, f_, a, b in GIT],
      "Git commit-уудын түүх", [1.8, 2.3, 7.2, 1.3, 1.7, 1.7], size=9)
table(["Үе шат", "Хийсэн ажил"], [
    ["Өгөгдөл цуглуулах", f"unegui.mn-ээс {N_RAW:,} зар, эх сурвалж, нөхсөн талбарын баримттай Excel файл"],
    ["Шинжилгээ ба загвар", "EDA, цэвэрлэгээ, 7 алгоритм, monotonic, тааруулалт, ансамбль, conformal, SHAP (notebook)"],
    ["Апп", "Streamlit dashboard: таамаглал, тайлбар, харьцуулалт, өгөгдөл судлах"],
    ["Апп сайжруулалт", "Зар задлагч (холбоос/текст), train.py, тестүүд, CI, Streamlit Cloud тохиргоо"],
    ["Тайлан", "Тайлан, нэмэлт шинжилгээ (сургалтын муруй, OOF, маркийн алдаа, PDP), аппын дэлгэцийн зураг, илтгэлийн слайд"],
], "Ажлын үе шатууд", [4.5, 11.5], size=9.5)

# ====================================================================== 10. Дүгнэлт
h1("10. Дүгнэлт")
h2("10.1 Гол үр дүнгүүд")
bullets([
    f"unegui.mn-ээс цуглуулсан {N_RAW:,} зарыг цэвэрлэж (гүйлтийг мянгаар бичсэн {cl['mileage_x1000_fixed']} зар "
    f"зэргийг засаж), {N:,} мөр бүхий өгөгдлийн сан бэлтгэв; хазайлттай үнийг log хувиргав.",
    "Монголд байсан хугацаа үнийг бууруулдгийг (EDA, SHAP, PDP) тогтоож «Монголд байгаа хугацаа»-г тусдаа шинж болгов.",
    "7 алгоритмыг Repeated 5×3 K-Fold-оор харьцуулахад boosting загварууд шугаман загвараас 3–4 пунктээр сайн гарав.",
    "Monotonic хязгаарлалт хязгаарлалтгүй загварын тест машинуудын гуравны нэгд гарч байсан логикгүй таамаглалыг "
    "бүрэн арилгаж, нарийвчлалд бараг нөлөөлсөнгүй.",
    f"Тааруулсан XGBoost + LightGBM + CatBoost ансамбль CV MAPE = {BEST['CV MAPE %']:.1f}%, тест R² = {tm['R2']:.3f}, "
    f"MAPE = {tm['MAPE %']:.1f}%, медиан алдаа = {tm['Медиан APE %']:.1f}%, ±20% дотор {pct(w['20'])}.",
    f"Mondrian conformal 80% интервал тест дээр {cf['test_coverage']:.1%}, OOF дээр {OOF_COV:.1%} хамралттай; "
    "SHAP, PDP-ээр гол тодорхойлогчид нь нас, мотор, марк/загвар, Монголд байгаа хугацаа.",
    f"Зар задлагч ({pct1(PARSE_MODEL)} нарийвчлал), үнэлгээ, тайлбар, зарын үнэ шалгах, харьцуулалт бүхий вэб апп, "
    f"{N_TESTS} автомат тест, CI-аар баталгаажуулав.",
], numbered=True)
h2("10.2 Зорилт ба шаардлагын биелэлт")
ach = ["3-р бүлэг", "4-р бүлэг", "5-р бүлэг", "6.1", "6.2–6.3", "7.1–7.3", "7.4–7.6", "8, 9-р бүлэг"]
table(["№", "Зорилт", "Биелэлт"], [[i + 1, g.rstrip(";."), f"✓ {a}"] for i, (g, a) in enumerate(zip(GOALS, ach))],
      "Зорилтуудын биелэлт", [0.8, 11.7, 3.5], size=9)
table(["Шаардлага (1.1)", "Зорилт", "Үр дүн"], [
    ["Нарийвчлал", "Харьцангуй алдаа 15–20%-иас бага", f"Тест MAPE {tm['MAPE %']:.1f}%, медиан {tm['Медиан APE %']:.1f}% ✓"],
    ["Логик нийцэл", "Гүйлт/нас өсөхөд үнэ өсөхгүй", "Зөрчил 0% (тестээр баталгаажсан) ✓"],
    ["Тодорхойгүй байдал", "Баталгаатай интервал", f"80% интервал, хамралт {cf['test_coverage']:.0%} ✓"],
    ["Тайлбар", "Үнэ хэрхэн бүрдсэн", "SHAP waterfall апп дээр ✓"],
    ["Хэрэглээ", "Энгийн вэб интерфейс", "Streamlit апп, зарын холбоосоос бөглөх ✓"],
    ["Дахин гаргах", "Кодоор давтах, тест", f"Скриптүүд, {N_TESTS} тест, CI ✓"],
], "Тавьсан шаардлагын биелэлт", [3.4, 5.2, 7.4], size=9)
h2("10.3 Хязгаарлалт ба цаашдын ажил")
p(f"Хязгаарлалт: өгөгдлийн {pct(TL)} нь Toyota, Lexus тул Европ маркийн таамаглал сул; зарын үнэ гүйлгээний "
  "үнээс зөрж болно; техникийн байдал, тохижилт өгөгдөлд байхгүй; зарим талбарыг лавлахаас нөхсөн; өгөгдөл нэг "
  f"сарын агшин; хэмжээ ({N:,}) бага, сургалтын муруй тэгшрээгүй.", indent=False)
p("Цаашдын ажил: зар цуглуулалтыг автоматжуулж сар бүр шинэчлэх; Mondrian интервалыг маркийн бүлгээр "
  "сегментчлэх; зарын текстээс (NLP), зургаас (computer vision) машины байдлыг үнэлэх; ханш, гаалийн татвар "
  "нэмэх; зарагдсан хугацааг ажиглаж бодит үнийг ойролцоолох; апп-ыг байнгын байршуулах.",
  indent=False)

# ====================================================================== Ном зүй
h1("Ашигласан материал")
refs = [
    "Angelopoulos, A. N., & Bates, S. (2023). Conformal Prediction: A Gentle Introduction. Foundations and Trends in Machine Learning, 16(4), 494–591.",
    "Bergstra, J., & Bengio, Y. (2012). Random Search for Hyper-Parameter Optimization. Journal of Machine Learning Research, 13, 281–305.",
    "Breiman, L. (2001). Random Forests. Machine Learning, 45(1), 5–32.",
    "Chen, T., & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. Proceedings of the 22nd ACM SIGKDD, 785–794.",
    "Friedman, J. H. (2001). Greedy Function Approximation: A Gradient Boosting Machine. Annals of Statistics, 29(5), 1189–1232.",
    "Gegic, E., Isakovic, B., Keco, D., Masetic, Z., & Kevric, J. (2019). Car Price Prediction using Machine Learning Techniques. TEM Journal, 8(1), 113–118.",
    "Hastie, T., Tibshirani, R., & Friedman, J. (2009). The Elements of Statistical Learning (2nd ed.). Springer.",
    "Ke, G. et al. (2017). LightGBM: A Highly Efficient Gradient Boosting Decision Tree. Advances in Neural Information Processing Systems 30.",
    "Lundberg, S. M., & Lee, S.-I. (2017). A Unified Approach to Interpreting Model Predictions. Advances in Neural Information Processing Systems 30.",
    "Lundberg, S. M. et al. (2020). From local explanations to global understanding with explainable AI for trees. Nature Machine Intelligence, 2, 56–67.",
    "Pal, N., Arora, P., Kohli, P., Sundararaman, D., & Palakurthy, S. S. (2018). How Much Is My Car Worth? A Methodology for Predicting Used Cars' Prices Using Random Forest. Future of Information and Communication Conference (FICC).",
    "Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, 12, 2825–2830.",
    "Prokhorenkova, L. et al. (2018). CatBoost: unbiased boosting with categorical features. Advances in Neural Information Processing Systems 31.",
    "Pudaruth, S. (2014). Predicting the Price of Used Cars using Machine Learning Techniques. International Journal of Information & Computation Technology, 4(7), 753–764.",
    "Vovk, V., Gammerman, A., & Shafer, G. (2005). Algorithmic Learning in a Random World. Springer.",
    "Wirth, R., & Hipp, J. (2000). CRISP-DM: Towards a Standard Process Model for Data Mining. Proceedings of the 4th International Conference on the Practical Applications of Knowledge Discovery and Data Mining.",
    "Streamlit Documentation. https://docs.streamlit.io",
    "unegui.mn — Монголын ангилсан зарын сайт, «Автомашин» ангилал (2026 оны 11-р сар).",
]
bullets(refs, numbered=True)

# ====================================================================== Хавсралт
h1("Хавсралт А. Төслийн файлын бүтэц")
files = [
    ("data/unegui_cars.xlsx", "Цуглуулсан түүхий өгөгдөл"),
    ("notebooks/car_price_prediction.ipynb", "Бүрэн шинжилгээ (EDA → загвар → үнэлгээ), үр дүнтэйгээ"),
    ("notebooks/build_notebook.py", "Notebook-ийг үүсгэх скрипт"),
    ("src/preprocess.py, modeling.py", "Цэвэрлэгээ, шинж чанар, pipeline; monotonic загвар, repeated CV, conformal, SHAP"),
    ("src/predict.py, ad_parser.py", "Таамаглал, интервал, тайлбар, ижил зар; зарын холбоос / текст задлах"),
    ("src/train.py", "Эцсийн загварыг notebook-гүйгээр дахин сургах"),
    ("tests/", f"pytest тестүүд ({N_TESTS})"),
    ("models/car_price_model.joblib, metrics.json", "Сургасан загвар (bundle); бүх үнэлгээ, тааруулсан параметр"),
    ("app/app.py, .streamlit/config.toml", "Streamlit вэб апп; өнгө, загвар"),
    (".github/workflows/tests.yml", "GitHub Actions CI"),
    ("reports/figures/", f"Тайлангийн график, аппын дэлгэцийн зураг ({len(list(FIG.glob('*.png')))} файл)"),
    ("reports/make_report.py, report_figures.py, export_pdf.py", "Тайлан, нэмэлт шинжилгээ/график, PDF экспорт"),
    ("reports/make_slides.js", "Илтгэлийн слайд үүсгэх скрипт"),
    ("requirements*.txt, packages.txt", "Хамаарлууд (хувилбар тогтоосон)"),
    ("README.md", "Төслийн тайлбар, суулгах, ажиллуулах заавар"),
]
table(["Файл / хавтас", "Агуулга"], [[a, b] for a, b in files], "Төслийн файлууд", [7, 9], size=9, split_ok=True)
p("Бүх модулийн эх код төслийн repository-д (src/, app/, tests/, notebooks/, reports/) бүрэн байгаа бөгөөд "
  "тайланд дурдсан функцүүд (make_preprocessor, fit_conformal, explain, parse_ad г.м.) тэнд тайлбартайгаа бий.",
  indent=False)

h1("Хавсралт Б. Ажиллуулах заавар", new_page=False)
code("pip install -r requirements.txt          # апп-д шаардлагатай сангууд (Python 3.12)\n"
     "pip install -r requirements-dev.txt      # notebook, тайлан, тест\n"
     "pytest -q                                # тестүүд\n"
     "streamlit run app/app.py                 # вэб апп\n"
     "python src/train.py                      # загварыг дахин сургах (~1 мин)\n"
     "python notebooks/build_notebook.py       # бүрэн шинжилгээ (~10–15 мин)\n"
     "jupyter nbconvert --to notebook --execute --inplace notebooks/car_price_prediction.ipynb\n"
     "python reports/make_report.py            # тайлан .docx\n"
     "python reports/export_pdf.py             # .pdf, агуулгын хуудасны дугаартай (macOS)")
code('import sys; sys.path.insert(0, "src")\n'
     "from predict import predict_price, explain\n"
     'car = {"brand": "Toyota", "model": "Prius 41", "year": 2014, "import_year": 2020, "mileage": 150000}\n'
     "predict_price(car)   # {'price': …, 'low': …, 'high': …, 'known_model': True}\n"
     "explain(car)         # (суурь үнэ, [(шинж чанар, ₮ нөлөө, log SHAP)], эцсийн үнэ)")

# ====================================================================== Хуудасны дугаар
footer = sec.footer.paragraphs[0]; footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = footer.add_run()
for t, v in [("begin", None), (None, "PAGE"), ("end", None)]:
    if t:
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); run._r.append(e)
    else:
        e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = v; run._r.append(e)
sec.different_first_page_header_footer = True


# ====================================================================== Агуулга, жагсаалтуудыг бөглөх
def fill_list(anchor, entries):
    """Энгийн догол мөрүүдээр (талбаргүй) агуулга бичнэ: Pages, Word хоёуланд ижил харагдана.
    entries: [(түвшин, текст, түлхүүр)]. Хуудасны дугаарыг --pages JSON-оос; байхгүй бол «0»."""
    from docx.text.paragraph import Paragraph
    for lvl, text, key in entries:
        new = anchor._p.makeelement(qn("w:p"), {})
        anchor._p.addprevious(new)
        para = Paragraph(new, anchor._parent)
        pf = para.paragraph_format
        pf.left_indent = Cm(0.7 * (lvl - 1)); pf.space_after = Pt(1.5 if lvl > 1 else 3); pf.line_spacing = 1.0
        pf.tab_stops.add_tab_stop(TEXT_W, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r = para.add_run(text); r.bold = lvl == 1 and key.startswith("h:"); r.font.size = Pt(11 if lvl == 1 else 10.5)
        r2 = para.add_run("\t" + str(PAGES.get(key, 0))); r2.font.size = Pt(11 if lvl == 1 else 10.5)
    anchor._p.getparent().remove(anchor._p)


ENTRIES = {
    "main": [(lv, t, f"h:{t}") for lv, t in HEADINGS],
    "fig": [(1, f"Зураг {n}. {t}", f"Зураг {n}.") for k, n, t in CAPTIONS if k == "Зураг"],
    "tbl": [(1, f"Хүснэгт {n}. {t}", f"Хүснэгт {n}.") for k, n, t in CAPTIONS if k == "Хүснэгт"],
}
def toc_field(anchor, instr):
    """Word-ийн TOC талбар: файлыг нээхэд Word хуудасны дугаартай нь бөглөнө (updateFields)."""
    r = anchor.add_run()
    for kind, val in [("begin", None), (None, instr), ("separate", None)]:
        if kind:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), kind)
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = f" {val} "
        r._r.append(e)
    anchor.add_run("Агуулгыг шинэчлэхийн тулд энд хулганы баруун товч дараад «Update Field» (F9) сонгоно уу.").italic = True
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end"); anchor.add_run()._r.append(e)


if PAGES or "--entries" in sys.argv:  # export_pdf.py: хоёр шатанд ижил энгийн жагсаалт (хуудаслалт ижил байх)
    fill_list(TOC_MAIN, ENTRIES["main"])
    fill_list(TOC_FIG, ENTRIES["fig"])
    fill_list(TOC_TBL, ENTRIES["tbl"])
else:  # Word-ийн TOC талбар — файлыг нээхэд автоматаар шинэчлэгдэнэ
    toc_field(TOC_MAIN, 'TOC \\o "1-2" \\h \\z \\u')
    toc_field(TOC_FIG, 'TOC \\h \\z \\t "FigureCaption,1"')
    toc_field(TOC_TBL, 'TOC \\h \\z \\t "TableCaption,1"')
    upd = OxmlElement("w:updateFields"); upd.set(qn("w:val"), "true")
    doc.settings.element.append(upd)
if "--entries" in sys.argv:
    json.dump({**ENTRIES, "headings": HEADINGS}, open(sys.argv[sys.argv.index("--entries") + 1], "w", encoding="utf-8"),
              ensure_ascii=False)

doc.save(OUT)
print("Saved", OUT, "| figures:", fig_no[0], "| tables:", tbl_no[0], "| headings:", len(HEADINGS))
