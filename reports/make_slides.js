const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/Users/dorjsuren/.claude/skills/synced/ffcb4410-f1c3-4bdb-b75d-577e351717a4_0673c4d0-25ec-4af2-be5b-72e6d9e524c0/pptx/scripts/apply_theme.js");
const P = "/Users/dorjsuren/Desktop/Uni/3A/Өгөгдлийн ухааны төсөл I/Biy_daalt/Tusul/car_price_project/";
const FIG = P + "reports/figures/";
const OUT = P + "reports/Илтгэл_Машины_үнэ_таамаглал.pptx";

const THEME = { name: "Car Price", headFontFace: "Arial", bodyFontFace: "Calibri",
  colors: { dk1: "1B1F2A", lt1: "FFFFFF", dk2: "3A4556", lt2: "F1F3F6",
    accent1: "E8892B", accent2: "2E6DB4", accent3: "3E9B6A", accent4: "C9483F",
    accent5: "8A94A6", accent6: "F2C14E", hlink: "2E6DB4", folHlink: "6B4FA0" } };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "Авто машины үнэ таамаглах";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({ title: "TITLE_DARK", background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.6, fontSize: 48, bold: true, color: C.background1, align: "left", valign: "bottom", fontFace: THEME.headFontFace }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 11.7, h: 1.0, fontSize: 22, color: C.accent1, align: "left", valign: "top" }, text: "" } },
  ] });
pres.defineSlideMaster({ title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 32, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0, fontFace: THEME.headFontFace }, text: "" } },
    { text: { text: "Авто машины үнэ таамаглах  ·  Өгөгдлийн ухааны төсөл", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: C.accent5, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent5, align: "right" } });
pres.defineSlideMaster({ title: "END_DARK", background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 32, bold: true, color: C.background1, align: "left", valign: "middle", margin: 0, fontFace: THEME.headFontFace }, text: "" } },
  ] });

const H = { amber: "E8892B", blue: "2E6DB4", grey: "8A94A6", grid: "E3E6EB", text: "3A4556" };
const shadow = () => ({ type: "outer", color: "000000", opacity: 0.12, blur: 6, offset: 2, angle: 90 });

function numCircle(s, n, x, y, d = 0.5, fill = C.accent1) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" }, objectName: "num" + n });
  s.addText(String(n), { x, y, w: d, h: d, fontSize: d > 0.45 ? 18 : 14, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true });
}
function card(s, x, y, w, h, fill = C.background2) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { type: "none" } });
}
function stat(s, x, y, w, big, label, color = C.accent1, h = 1.5, bg = C.background2, lc = C.text2) {
  card(s, x, y, w, h, bg);
  s.addText(big, { x: x + 0.25, y: y + 0.15, w: w - 0.5, h: 0.8, fontSize: 40, bold: true, color, margin: 0, valign: "middle", isTextBox: true, fontFace: THEME.headFontFace });
  s.addText(label, { x: x + 0.25, y: y + 0.95, w: w - 0.5, h: h - 1.05, fontSize: 14, color: lc, margin: 0, valign: "top", isTextBox: true });
}
const sec = (t) => pres.addSection({ title: t });

// 1 Title

// ---------------------------------------------------------------- Тоон үр дүн (models/metrics.json-оос)
const M = JSON.parse(require("fs").readFileSync(P + "models/metrics.json", "utf8"));
const TM = M.test_metrics, CL = M.clean_log;
const ENS = M.tuned_results.find((r) => r["Загвар"] === M.selected_model);
const MONO = Object.fromEntries(M.monotonic.map((r) => [r["Загвар"] + "|" + r["Төрөл"], r]));
const VK = "Зөрчилтэй машин % (+20,000 км → үнэ өссөн)";
const N_TEST = M.conformal.segments.reduce((a, s) => a + s["Тест тоо"], 0);
const f1 = (x) => x.toFixed(1), pct = (x) => Math.round(100 * x) + "%";
const N_RAW = CL.rows_final + CL.unknown_brand_removed + CL.duplicates_removed;
const num = (x) => x.toLocaleString("en-US");
// Тайлангаас (bundle-ийн OOF, тестүүд) — make_report.py-тэй ижил тооцоо
const OOF = { cheap: 9.9, exp: 9.8, cov: 80.3 };
const N_TESTS = 24, PARSE = 97.3;
const img = (s, name, x, y, w, ratio, alt, opts = {}) =>
  s.addImage({ path: FIG + name + ".png", x, y, w, h: w * ratio, altText: alt, ...opts });

// Хэвтээ баганан график — PowerPoint-ийн дүрсээр (Keynote, Google Slides-д ч харагдана)
function hbars(s, x, y, w, h, title, labels, values, colors, vmin, fmt = (v) => v.toFixed(1) + "%") {
  s.addText(title, { x, y, w, h: 0.4, fontSize: 14, bold: true, color: C.text2, margin: 0, isTextBox: true });
  const labW = 2.7, valW = 0.8, barW = w - labW - valW - 0.1, top = y + 0.55, rowH = (h - 0.55) / labels.length;
  const vmax = Math.max(...values);
  labels.forEach((lab, i) => { const yy = top + i * rowH, bh = Math.min(0.42, rowH * 0.7);
    const bw = Math.max(0.05, barW * (values[i] - vmin) / (vmax - vmin));
    s.addText(lab, { x, y: yy, w: labW - 0.1, h: rowH, fontSize: 13, color: C.text2, align: "right", valign: "middle", margin: 0, isTextBox: true });
    s.addShape(pres.shapes.RECTANGLE, { x: x + labW, y: yy + (rowH - bh) / 2, w: bw, h: bh, fill: { color: colors[i] }, line: { type: "none" }, objectName: "bar-" + i });
    s.addText(fmt(values[i]), { x: x + labW + bw + 0.08, y: yy, w: valW, h: rowH, fontSize: 13, bold: true, color: C.text1, valign: "middle", margin: 0, isTextBox: true }); });
}

// 1 Нүүр
sec("Танилцуулга");
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Танилцуулга" });
s.addText("Авто машины үнэ таамаглах систем", { placeholder: "title" });
s.addText("«Өгөгдлийн ухааны төсөл I» — бие даалтын ажил", { placeholder: "body" });
s.addText(`unegui.mn · ${num(N_RAW)} зар · Машин сургалт · Streamlit вэб апп`, { x: 0.8, y: 6.2, w: 11.7, h: 0.5, fontSize: 16, color: C.accent5, margin: 0, isTextBox: true });
s.addNotes("Сайн байцгаана уу. Миний бие даалтын сэдэв бол «Авто машины үнэ таамаглах систем». unegui.mn сайтаас цуглуулсан машины зарын өгөгдөл дээр үнэ таамаглах загвар бүтээж, түүнийгээ вэб апп болгосон.");

// 2 Асуудал ба зорилго
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Танилцуулга" });
s.addText("Асуудал ба зорилго", { placeholder: "title" });
card(s, 0.6, 1.5, 5.9, 5.1);
s.addText("Асуудал", { x: 0.95, y: 1.75, w: 5.2, h: 0.5, fontSize: 22, bold: true, color: C.accent4, margin: 0, isTextBox: true });
s.addText([
  { text: "Зарын үнэ зах зээлийн үнэд нийцэж байгаа эсэхийг мэдэхэд хэцүү", options: { bullet: true, breakLine: true } },
  { text: "Үнэ марк, загвар, он, гүйлт, мотор, Монголд орж ирсэн хугацаа зэрэг олон хүчин зүйлээс хамаарна", options: { bullet: true, breakLine: true } },
  { text: "Монголын зах зээлд зориулсан нээлттэй, тоон үнэлгээний хэрэгсэл бараг байхгүй", options: { bullet: true } },
], { x: 0.95, y: 2.4, w: 5.2, h: 3.9, fontSize: 16, color: C.text2, paraSpaceAfter: 12, valign: "top", margin: 0, isTextBox: true });
card(s, 6.8, 1.5, 5.9, 5.1, C.text1);
s.addText("Зорилго", { x: 7.15, y: 1.75, w: 5.2, h: 0.5, fontSize: 22, bold: true, color: C.accent1, margin: 0, isTextBox: true });
const goals = ["Бодит зарын өгөгдөл цуглуулж цэвэрлэх", "7 алгоритмыг харьцуулж, шилдгийг сонгох", "Логиктой, интервал ба тайлбартай таамаглал", "Хэрэглэгчид зориулсан вэб апп, тест, CI"];
goals.forEach((g, i) => { const y = 2.45 + i * 0.95; numCircle(s, i + 1, 7.15, y, 0.45);
  s.addText(g, { x: 7.8, y: y - 0.1, w: 4.6, h: 0.65, fontSize: 16, color: C.background1, valign: "middle", margin: 0, isTextBox: true }); });
s.addNotes("Машин худалдаж авах, зарах үед тухайн үнэ зөв эсэхийг мэдэхэд хэцүү. Тиймээс бодит зарын өгөгдөл дээр суурилсан, тайлбарлагдахуйц үнэлгээний хэрэгсэл бүтээхийг зорьсон.");

// 3 CRISP-DM
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Танилцуулга" });
s.addText("Ажлын арга зүй: CRISP-DM", { placeholder: "title" });
img(s, "20_crisp_dm", 0.9, 1.4, 11.5, 615 / 1635, "CRISP-DM үе шатууд ба энэ төсөлд хийсэн ажил");
card(s, 0.6, 5.95, 12.1, 0.85);
s.addText([{ text: "Давтамжтай процесс: ", options: { bold: true, color: C.text1 } },
  { text: "үнэлгээнд илэрсэн monotonic зөрчил загварчлалыг, сегментийн алдааны шинжилгээ интервалын аргыг өөрчилсөн.", options: { color: C.text2 } }],
  { x: 0.9, y: 5.95, w: 11.5, h: 0.85, fontSize: 15, valign: "middle", margin: 0, isTextBox: true });
s.addNotes("Ажлыг өгөгдлийн ухааны стандарт CRISP-DM арга зүйн зургаан үе шатаар хийсэн: асуудлыг ойлгох, өгөгдлийг ойлгох, бэлтгэх, загварчлах, үнэлэх, хэрэгжүүлэх. Энэ нь шугаман биш — үнэлгээний үр дүнгээр өмнөх алхам руу буцаж сайжруулсан.");

// 4 Өгөгдөл
sec("Өгөгдөл");
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Өгөгдөл" });
s.addText("Өгөгдөл: unegui.mn-ийн машины зарууд", { placeholder: "title" });
[[num(N_RAW), "цуглуулсан зар"], [num(CL.rows_final), "цэвэрлэсний дараах мөр"], ["17", "загварт орсон шинж чанар"], ["78%", "нь Toyota ба Lexus"]]
  .forEach(([b, l], i) => stat(s, 0.6 + i * 3.1, 1.45, 2.8, b, l, i === 3 ? C.accent2 : C.accent1, 1.45));
img(s, "02_brands", 1.15, 3.15, 11.0, 735 / 2084, "Маркаар зарын тоо ба үнийн тархалт");
s.addNotes(`Өгөгдлийг unegui.mn сайтаас цуглуулсан. Нийт ${num(N_RAW)} зар, цэвэрлэсний дараа ${num(CL.rows_final)} мөр үлдсэн. Бөглөөгүй хөтлөгч, төрөл зэрэг талбарыг ижил загварын зар, үйлдвэрлэгчийн каталогоос нөхөж, эх сурвалжийг нь тэмдэглэсэн. Toyota, Lexus нийт зарын 78%-ийг эзэлдэг.`);

// 5 Цэвэрлэгээ ба шинж чанар
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Өгөгдөл" });
s.addText("Цэвэрлэгээ ба шинж чанар үүсгэх", { placeholder: "title" });
s.addText("Цэвэрлэгээ", { x: 0.6, y: 1.45, w: 5.9, h: 0.5, fontSize: 20, bold: true, color: C.text1, margin: 0, isTextBox: true });
const clean = [[String(CL.unknown_brand_removed), "марк тодорхойгүй зар хассан"], [String(CL.mileage_x1000_fixed), "мянгаар бичсэн гүйлтийг зассан (×1000)"],
  [String(CL.mileage_too_high_to_nan), "1 сая км-ээс их гүйлтийг хоосон болгосон"], ["EV", "цахилгаан машины мотор = 0, хоосон ангилал = «Тодорхойгүй»"]];
clean.forEach(([n, t], i) => { const y = 2.1 + i * 1.15; card(s, 0.6, y, 5.9, 0.95);
  s.addText(n, { x: 0.8, y, w: 1.1, h: 0.95, fontSize: 26, bold: true, color: C.accent1, valign: "middle", margin: 0, isTextBox: true });
  s.addText(t, { x: 1.95, y, w: 4.4, h: 0.95, fontSize: 15, color: C.text2, valign: "middle", margin: 0, isTextBox: true }); });
s.addText("Шинж чанар", { x: 6.9, y: 1.45, w: 5.8, h: 0.5, fontSize: 20, bold: true, color: C.text1, margin: 0, isTextBox: true });
const feats = [["Нас", "= 2026 − үйлдвэрлэсэн он"], ["Монголд байгаа жил", "= 2026 − орж ирсэн он"], ["log(гүйлт)", "хазайлтыг багасгах"], ["Марк + Загвар", "Target Encoding (CatBoost-д шууд)"], ["Бусад ангилал", "One-Hot; бүгд нэг Pipeline дотор"]];
feats.forEach(([a, b], i) => { const y = 2.1 + i * 0.9; numCircle(s, i + 1, 6.9, y + 0.1, 0.45, C.accent2);
  s.addText([{ text: a, options: { bold: true, color: C.text1, breakLine: true } }, { text: b, options: { color: C.text2 } }],
    { x: 7.55, y: y - 0.05, w: 5.1, h: 0.8, fontSize: 15, valign: "middle", margin: 0, isTextBox: true }); });
s.addNotes("Түүхий өгөгдөлд алдаа их байсан: зарим гүйлтийг мянгаар бичсэн, зарим нь бодит бус их утгатай. Эдгээрийг засаж, машины нас, Монголд байгаа жил зэрэг шинэ шинж чанар үүсгэсэн. Бүх хувиргалтыг scikit-learn Pipeline дотор хийж мэдээлэл алдагдахаас сэргийлсэн.");

// 6 log(үнэ)
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Өгөгдөл" });
s.addText("Үнийн тархалт: яагаад log(үнэ)?", { placeholder: "title" });
img(s, "01_price_distribution", 0.9, 1.4, 11.5, 660 / 1932, "Үнэ ба log(үнэ)-ийн тархалт");
card(s, 0.6, 5.55, 12.1, 1.15);
s.addText([{ text: "Үнэ хүчтэй баруун тийш хазайлттай ", options: { bold: true, color: C.text1 } },
  { text: "(ихэнх нь 100 сая ₮-өөс доош, цөөн нь 1 тэрбум хүртэл). log хувиргалтын дараа тархалт хэвийн хэлбэртэй болж, загвар хямд ба үнэтэй машиныг ижил харьцангуй алдаагаар сурна.", options: { color: C.text2 } }],
  { x: 0.9, y: 5.55, w: 11.5, h: 1.15, fontSize: 15, valign: "middle", margin: 0, isTextBox: true });
s.addNotes("Үнийн тархалт маш хазайлттай. Тиймээс зорилтот хувьсагчаар log(үнэ)-г авч, таамагласны дараа буцааж хувиргасан. Ингэснээр алдааг хувиар хэмжихэд тохиромжтой болсон.");

// 7 Монголд унаагүй машин
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Өгөгдөл" });
s.addText("Монголд байсан хугацаа үнийг бууруулна", { placeholder: "title" });
img(s, "23_import_status", 0.6, 1.5, 8.6, 644 / 1933, "Монголд байгаа хугацаа ба үнэ: ижил насны машинууд");
stat(s, 9.6, 1.5, 3.1, "4-р", "хамгийн чухал хүчин зүйл (SHAP)", C.accent1, 1.45);
s.addText("Монголд байх хугацаа уртсах тусам медиан үнэ буурна. Насаар нь харьцуулахад холимог тул «Монголд байгаа жил»-ийг тусдаа шинж болгож, нөлөөг загвараар үнэлсэн.",
  { x: 9.6, y: 3.2, w: 3.1, h: 2.6, fontSize: 15, color: C.text2, valign: "top", margin: 0, isTextBox: true });
s.addText("Бусад ажиглалт: жийп, 4WD машин ~2 дахин үнэтэй; хайбрид «хямд» харагддаг нь Prius, Aqua давамгайлсантай холбоотой (учир шалтгаан биш).",
  { x: 0.6, y: 4.6, w: 8.6, h: 1.2, fontSize: 14, italic: true, color: C.accent5, valign: "top", margin: 0, isTextBox: true });
s.addNotes("Монголд байсан хугацаа уртсах тусам медиан үнэ буурдаг. Ижил насныхныг харьцуулахад 10-аас дээш настайд Монголд унаагүй нь үнэтэй, харин шинэ машинд эсрэгээрээ: Монголд унаж байсан шинэ машинуудын ихэнх нь дилерээр орж ирсэн том моторт, зөв хүрдтэй жийп. Энгийн медиан холимог тул нөлөөг бусад хүчин зүйлийг тооцсон загвараар үнэлсэн. Энэ дүгнэлтээр «Монголд байгаа жил» гэсэн шинж чанар үүсгэсэн бөгөөд SHAP шинжилгээгээр 4-р чухал хүчин зүйл болсон.");

// 8 Арга зүй
sec("Загварчлал");
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Загварчлал" });
s.addText("Загварчлалын арга зүй", { placeholder: "title" });
const steps = [["Repeated 5×3 K-Fold", "7 алгоритмыг 15 удаагийн үнэлгээний дундаж ± хазайлтаар харьцуулсан"],
  ["Monotonic хязгаарлалт", "Нас, гүйлт өсөхөд үнэ заавал буурна"],
  ["Гиперпараметр тааруулалт", "RandomizedSearchCV — XGBoost, LightGBM, CatBoost"],
  ["Ансамбль", "Тааруулсан 3 загварын дундаж (Voting)"],
  ["Conformal prediction", "Үнийн сегмент бүрт 80% хамралттай интервал"],
  ["SHAP тайлбар", "Таамаглал бүрийг шинж чанарын хувь нэмэрт задална"]];
steps.forEach(([a, b], i) => { const col = i % 3, row = Math.floor(i / 3); const x = 0.6 + col * 4.1, y = 1.55 + row * 2.6;
  card(s, x, y, 3.8, 2.3); numCircle(s, i + 1, x + 0.3, y + 0.3, 0.55);
  s.addText(a, { x: x + 0.3, y: y + 0.95, w: 3.2, h: 0.5, fontSize: 18, bold: true, color: C.text1, margin: 0, isTextBox: true });
  s.addText(b, { x: x + 0.3, y: y + 1.45, w: 3.2, h: 0.75, fontSize: 14, color: C.text2, margin: 0, valign: "top", isTextBox: true }); });
s.addNotes("Загваруудыг давтагдсан K-Fold-оор найдвартай харьцуулсан. Нас, гүйлт өсөхөд үнэ буурах ёстой гэсэн дүрмийг monotonic хязгаарлалтаар хэрэгжүүлсэн. Шилдэг гурван бустинг загварыг тааруулж ансамбль болгосон. Мөн үнийн интервал болон SHAP тайлбар гаргасан.");

// 9 Загваруудын харьцуулалт (native chart)
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Загварчлал" });
s.addText("Загваруудын харьцуулалт", { placeholder: "title" });
const all = [...M.baseline_results, ...M.tuned_results].sort((a, b) => b["CV MAPE %"] - a["CV MAPE %"]);
const best = [...all].reverse();  // хамгийн сайн нь дээрээ
hbars(s, 0.6, 1.4, 7.7, 5.4, "Хөндлөн шалгалтын MAPE % (бага нь сайн)", best.map((r) => r["Загвар"]), best.map((r) => r["CV MAPE %"]),
  best.map((r) => (r["Загвар"] === M.selected_model ? H.amber : "B8C0CC")), 16);
stat(s, 8.6, 1.45, 4.1, f1(ENS["CV MAPE %"]) + "%", "Ансамбль (XGB+LGBM+CatBoost) — CV MAPE хамгийн бага, сонгосон", C.accent1, 1.65);
stat(s, 8.6, 3.3, 4.1, "~22%", "Шугаман загваруудын MAPE — бустингаас 3–4 пунктээр муу", C.accent5, 1.65);
s.addText("Сонголтыг тест өгөгдлөөр бус, хөндлөн шалгалтаар хийсэн: тест R² загвар хооронд 0.66–0.87 их хэлбэлздэг.",
  { x: 8.6, y: 5.15, w: 4.1, h: 1.4, fontSize: 14, italic: true, color: C.text2, valign: "top", margin: 0, isTextBox: true });
s.addNotes(`Шугаман регрессээс эхлээд бустинг хүртэл суурь 7 болон тааруулсан 3 загварыг харьцуулсан. XGBoost, LightGBM, CatBoost-ийн ансамбль хөндлөн шалгалтад хамгийн бага буюу ${f1(ENS["CV MAPE %"])}% алдаатай гарсан тул эцсийн загвараар сонгосон.`);

// 10 Monotonic
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Загварчлал" });
s.addText("Monotonic хязгаарлалт: логиктой таамаглал", { placeholder: "title" });
img(s, "12_monotonic_demo", 0.6, 1.55, 8.0, 660 / 1484, "Хязгаарлалттай ба хязгаарлалтгүй XGBoost-ийн гүйлтээс хамаарах үнэ");
const xu = MONO["XGBoost|Хязгаарлалтгүй"], xm = MONO["XGBoost|Monotonic"];
stat(s, 9.0, 1.55, 3.7, Math.round(xu[VK]) + "%", "хязгаарлалтгүй XGBoost-д +20,000 км гүйлт нэмэхэд үнэ ӨССӨН машин", C.accent4, 1.65);
stat(s, 9.0, 3.45, 3.7, "0%", "monotonic загварт ийм зөрчил огт гарахгүй", C.accent3, 1.65);
s.addText(`Алдааны өртөг бага: тест MAPE ${f1(xu["Тест MAPE %"])}% → ${f1(xm["Тест MAPE %"])}%`, { x: 9.0, y: 5.35, w: 3.7, h: 0.9, fontSize: 14, color: C.text2, margin: 0, valign: "top", isTextBox: true });
s.addText("Жишээ: нэг машины гүйлтийг өөрчлөхөд үнэ жигд буурна", { x: 0.6, y: 5.35, w: 8.0, h: 0.5, fontSize: 13, italic: true, color: C.accent5, margin: 0, isTextBox: true });
s.addNotes("Энгийн бустинг загвар зарим үед гүйлт нэмэгдэхэд үнийг өсгөж таамагладаг байсан — тест машинуудын гуравны нэгд ийм алдаа гарсан. Monotonic хязгаарлалт тавьснаар энэ зөрчил бүрэн арилж, нарийвчлал бараг өөрчлөгдөөгүй.");

// 11 Үр дүн
sec("Үр дүн");
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Үр дүн" });
s.addText("Үр дүн: тест өгөгдөл дээрх гүйцэтгэл", { placeholder: "title" });
[[f1(TM["MAPE %"]) + "%", "дундаж харьцангуй алдаа (MAPE)"], [f1(TM["Медиан APE %"]) + "%", "медиан харьцангуй алдаа"],
 [pct(M.within["20"]), "зарын таамаглал ±20%-ийн дотор"], [f1(100 * M.conformal.test_coverage) + "%", "80%-ийн интервалын бодит хамралт"]]
  .forEach(([b, l], i) => stat(s, 0.6 + i * 3.1, 1.4, 2.8, b, l, i === 3 ? C.accent2 : C.accent1, 1.45));
img(s, "08_actual_vs_pred", 2.15, 3.1, 9.0, 809 / 2083, "Бодит ба таамагласан үнэ, алдааны тархалт");
s.addNotes(`Тусгаарласан ${N_TEST} машины тест өгөгдөл дээр дундаж алдаа ${f1(TM["MAPE %"])}%, медиан алдаа ${f1(TM["Медиан APE %"])}% гарсан. Зарын ${pct(M.within["20"])} нь бодит үнээсээ 20%-иас бага зөрүүтэй. Бүх өгөгдлийн out-of-fold таамаглал ч ижил үр дүн өгсөн.`);

// 12 Хаана алдаа их вэ
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Үр дүн" });
s.addText("Загвар хаана сайн, хаана сул вэ?", { placeholder: "title" });
const seg = M.segment_errors;
hbars(s, 0.6, 1.4, 6.3, 4.7, "Үнийн сегментээр медиан алдаа % (тест)", seg.map((r) => r.seg), seg.map((r) => r["Медиан APE %"]),
  seg.map(() => H.blue), 0);
const weak = [["10%", "Toyota-гийн медиан алдаа — өгөгдөл их", C.accent3], ["23–40%", "Mercedes, BMW, Land Rover — зар цөөн", C.accent4],
  ["Өгөгдөл", "Сургалтын муруй тэгшрээгүй: илүү өгөгдөл = бага алдаа", C.accent2]];
weak.forEach(([b, l, c], i) => stat(s, 7.3, 1.45 + i * 1.75, 5.4, b, l, c, 1.5));
s.addText("Дунд сегмент (25–100 сая) хамгийн нарийвчлалтай; хямд машинд техникийн байдал, тансаг машинд тохижилт зарт байхгүй.",
  { x: 0.6, y: 6.4, w: 6.3, h: 0.5, fontSize: 12, italic: true, color: C.accent5, margin: 0, isTextBox: true });
s.addNotes("Алдааг сегмент, марк бүрээр задалж шинжилсэн. Дунд үнийн сегментэд алдаа хамгийн бага, хямд болон 200 саяас дээш машинд их. Toyota дээр загвар сайн, Европ маркуудад зар цөөн тул алдаа хоёр дахин их. Сургалтын муруйгаар өгөгдөл нэмэх нь хамгийн үр дүнтэй сайжруулалт болохыг харуулсан.");

// 13 Интервал ба зарын үнэлгээ
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Үр дүн" });
s.addText("Үнийн интервал ба зарын үнэлгээ", { placeholder: "title" });
img(s, "28_deal_distribution", 0.6, 1.5, 8.2, 615 / 1632, "Зарын үнэ таамаглалаас зөрөх тархалт ба гурван ангилал");
stat(s, 9.2, 1.45, 3.5, OOF.cheap + "%", "🟢 хямд зар", C.accent3, 1.45);
stat(s, 9.2, 3.1, 3.5, (100 - OOF.cheap - OOF.exp).toFixed(1) + "%", "🟡 зах зээлийн үнэд", C.accent6, 1.45);
stat(s, 9.2, 4.75, 3.5, OOF.exp + "%", "🔴 үнэтэй зар", C.accent4, 1.45);
s.addText("Mondrian conformal: үнийн 4 сегмент бүрт тусдаа 80% интервал (доош ~−14%, дээш ~+40%). Зарын үнэ интервалын доод хязгаараас доош бол «хямд», дээдээс дээш бол «үнэтэй» — онолын ~10% / ~10%-тай нийцнэ.",
  { x: 0.6, y: 4.85, w: 8.2, h: 1.3, fontSize: 15, color: C.text2, valign: "top", margin: 0, isTextBox: true });
s.addNotes("Ганц тооны оронд статистикийн баталгаатай 80%-ийн интервал гаргасан. Интервал нь тэгш бус — зарын үнэ заримдаа зах зээлээс хэт өндөр тавигддагийг тусгана. Энэ интервалаар зар бүрийг хямд, зах зээлийн үнэд, үнэтэй гэж ангилсан бөгөөд үр дүн онолын 10%, 80%, 10%-тай яг нийцсэн.");

// 14 SHAP
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Үр дүн" });
s.addText("Үнэд юу хамгийн их нөлөөлдөг вэ?", { placeholder: "title" });
img(s, "09_feature_importance", 0.6, 1.4, 5.4 * 1334 / 885, 885 / 1334, "Шинж чанарын ач холбогдол (SHAP)");
const top4 = [["Нас", "Машин хуучрах тусам үнэ хамгийн их буурна"], ["Мотор багтаамж", "Том мотортой машин үнэтэй (Land Cruiser, LX)"],
  ["Марк + Загвар", "Ижил онтой ч загвараас хамаарч үнэ хэд дахин зөрнө"], ["Монголд байгаа жил", "Монголд унасан хугацаа үнийг бууруулна"]];
top4.forEach(([a, b], i) => { const y = 1.5 + i * 1.3; numCircle(s, i + 1, 9.1, y, 0.5);
  s.addText([{ text: a, options: { bold: true, color: C.text1, breakLine: true, fontSize: 17 } }, { text: b, options: { color: C.text2 } }],
    { x: 9.75, y: y - 0.1, w: 2.95, h: 1.15, fontSize: 14, valign: "top", margin: 0, isTextBox: true }); });
s.addNotes("SHAP шинжилгээгээр машины нас, мотор багтаамж, марк-загвар, Монголд байгаа хугацаа дөрөв үнийг хамгийн их тодорхойлдог нь харагдсан. Гүйлт нас-тай хүчтэй хамааралтай тул нөлөө нь хуваагдсан. Өнгө, хаалга, хурдны хайрцаг бараг нөлөөгүй.");

// 15 Апп — үнэлгээ
sec("Вэб апп");
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Вэб апп" });
s.addText("Streamlit вэб апп: үнэлгээ", { placeholder: "title" });
img(s, "15_app_tab_valuation", 0.6, 1.35, 5.6 / (1401 / 1500), 1401 / 1500, "Аппын «Үнэлгээ» таб", { shadow: shadow() });
const appf = [["Үнэ + 80% интервал", "ховор загварт анхааруулга өгнө"], ["Зарын үнэ шалгах", "🟢 хямд / 🟡 зах зээлийн үнэд / 🔴 үнэтэй"],
  ["«Үнэ хэрхэн бүрдэв?»", "SHAP waterfall тайлбар"], ["Мэдрэмжийн муруй", "гүйлт, оноос хамаарах үнэ интервалтай"], ["4 таб", "Үнэлгээ · Харьцуулалт · Загвар · Өгөгдөл"]];
appf.forEach(([a, b], i) => { const y = 1.5 + i * 1.03; numCircle(s, i + 1, 7.2, y + 0.05, 0.42, C.accent2);
  s.addText([{ text: a, options: { bold: true, color: C.text1, breakLine: true } }, { text: b, options: { color: C.text2, fontSize: 13 } }],
    { x: 7.8, y: y - 0.05, w: 4.9, h: 0.95, fontSize: 15, valign: "top", margin: 0, isTextBox: true }); });
s.addNotes("Загварыг Streamlit дээр вэб апп болгосон. Хэрэглэгч машины мэдээллээ оруулахад үнийн таамаглал, 80%-ийн интервал гарна. Зарын үнийг оруулбал хямд эсвэл үнэтэй эсэхийг дүгнэнэ. Үнэ хэрхэн бүрдсэнийг SHAP графикаар харуулна.");

// 16 Апп — зар оруулах, харьцуулалт
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Вэб апп" });
s.addText("Зарын холбоосоос бөглөх ба зах зээлийн харьцуулалт", { placeholder: "title" });
img(s, "19_app_ad_import", 0.6, 1.4, 5.9, 1100 / 1500, "Зарын холбоосоос автоматаар бөглөсөн байдал", { shadow: shadow() });
img(s, "16_app_tab_market", 6.8, 1.4, 5.9, 1109 / 1500, "Зах зээлийн харьцуулалт таб", { shadow: shadow() });
s.addText(`Холбоосны slug ба зарын текстээс марк, загвар, он, гүйлт, мотор, үнийг уншина — загварыг ${PARSE}% зөв таньдаг`,
  { x: 0.6, y: 5.85, w: 5.9, h: 0.9, fontSize: 14, color: C.text2, valign: "top", margin: 0, isTextBox: true });
s.addText("Ижил төстэй 12 зар unegui.mn холбоостой; зар бүрийг out-of-fold таамаглалаар шударгаар үнэлнэ",
  { x: 6.8, y: 5.85, w: 5.9, h: 0.9, fontSize: 14, color: C.text2, valign: "top", margin: 0, isTextBox: true });
s.addNotes("Хэрэглэгч unegui.mn зарын холбоосоо буулгахад марк, загвар, он автоматаар бөглөгдөнө; зарын текстийг хуулбал гүйлт, мотор, үнэ ч уншигдана. Харьцуулалтын таб нь ижил төстэй заруудыг загварын үнэлгээтэй нь харуулна.");

// 17 Чанарын баталгаа
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Вэб апп" });
s.addText("Чанарын баталгаа ба дахин гаргах боломж", { placeholder: "title" });
const qa = [[String(N_TESTS), "pytest тест", "Цэвэрлэгээ, monotonic, SHAP-ийн нийлбэр, зар задлагч, сургалт — бүгд давсан"],
  ["CI", "GitHub Actions", "Push бүрт Python 3.12 дээр бүх тест автоматаар ажиллана"],
  ["1–2 мин", "train.py", "Шинэ өгөгдлөөр загварыг notebook-гүйгээр дахин сургана"],
  ["0", "гараар бичсэн тоо", "Notebook, загвар, тайлан, график бүгд скриптээр үүснэ (SEED = 42)"]];
qa.forEach(([b, t, d], i) => { const col = i % 2, row = Math.floor(i / 2); const x = 0.6 + col * 6.15, y = 1.5 + row * 2.6;
  card(s, x, y, 5.95, 2.3);
  s.addText(b, { x: x + 0.3, y: y + 0.2, w: 2.3, h: 0.9, fontSize: 36, bold: true, color: C.accent1, margin: 0, valign: "middle", isTextBox: true, fontFace: THEME.headFontFace });
  s.addText(t, { x: x + 2.7, y: y + 0.2, w: 3.0, h: 0.9, fontSize: 18, bold: true, color: C.text1, margin: 0, valign: "middle", isTextBox: true });
  s.addText(d, { x: x + 0.3, y: y + 1.2, w: 5.35, h: 0.95, fontSize: 14, color: C.text2, margin: 0, valign: "top", isTextBox: true }); });
s.addNotes(`Кодыг ${N_TESTS} автомат тестээр баталгаажуулсан, тэдгээр нь GitHub Actions дээр push бүрт ажилладаг. Загварыг дахин сургах скрипт, Streamlit Cloud-д байршуулах тохиргоо бэлэн. Тайлан дахь бүх тоо кодоос автоматаар гардаг.`);

// 18 Дүгнэлт
sec("Дүгнэлт");
s = pres.addSlide({ masterName: "END_DARK", sectionTitle: "Дүгнэлт" });
s.addText("Дүгнэлт ба цаашдын ажил", { placeholder: "title" });
const concl = [["Бодит өгөгдөл", `${num(CL.rows_final)} зарын цэвэр өгөгдлийн сан бүрдүүлсэн`],
  ["Найдвартай загвар", `Ансамбль: медиан алдаа ${f1(TM["Медиан APE %"])}%, зарын ${pct(M.within["20"])} нь ±20% дотор`],
  ["Логиктой, тайлбартай", "Monotonic дүрэм, conformal интервал, SHAP тайлбар"], ["Хэрэглэхэд бэлэн", `Streamlit апп, ${N_TESTS} тест, CI`]];
concl.forEach(([a, b], i) => { const y = 1.55 + i * 1.2; numCircle(s, i + 1, 0.6, y, 0.5);
  s.addText([{ text: a, options: { bold: true, color: C.background1, breakLine: true, fontSize: 18 } }, { text: b, options: { color: C.accent5 } }],
    { x: 1.3, y: y - 0.1, w: 5.6, h: 1.05, fontSize: 15, valign: "top", margin: 0, isTextBox: true }); });
card(s, 7.4, 1.45, 5.3, 4.9, C.text2);
s.addText("Цаашид", { x: 7.75, y: 1.7, w: 4.6, h: 0.5, fontSize: 20, bold: true, color: C.accent1, margin: 0, isTextBox: true });
s.addText([
  { text: "Өгөгдлийг тогтмол шинэчилж, хэмжээг нэмэгдүүлэх", options: { bullet: true, breakLine: true } },
  { text: "Европ марк, үнэтэй машины нарийвчлалыг сайжруулах", options: { bullet: true, breakLine: true } },
  { text: "Зарын текст (NLP), зураг ашиглаж машины байдлыг үнэлэх", options: { bullet: true, breakLine: true } },
  { text: "Ханш, гаалийн татвар, цаг хугацааны өөрчлөлтийг тооцох", options: { bullet: true } },
], { x: 7.75, y: 2.35, w: 4.6, h: 3.8, fontSize: 15, color: C.background1, paraSpaceAfter: 12, valign: "top", margin: 0, isTextBox: true });
s.addText("Анхаарал хандуулсанд баярлалаа!", { x: 0.6, y: 6.55, w: 12.1, h: 0.5, fontSize: 18, bold: true, color: C.accent1, margin: 0, isTextBox: true });
s.addNotes("Дүгнэхэд: бодит зарын өгөгдөл цуглуулж, логиктой, тайлбарлагдахуйц загвар бүтээж, хэрэглэхэд бэлэн апп болгосон. Цаашид өгөгдлийг нэмэх, үнэтэй машины таамаглалыг сайжруулах шаардлагатай. Анхаарал хандуулсанд баярлалаа, асуулт байвал хариулъя.");

(async () => { await pres.writeFile({ fileName: OUT }); await applyTheme(OUT, THEME); console.log("ok", OUT); })();
