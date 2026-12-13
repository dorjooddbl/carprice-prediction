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
sec("Танилцуулга");
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Танилцуулга" });
s.addText("Авто машины үнэ таамаглах систем", { placeholder: "title" });
s.addText("«Өгөгдлийн ухааны төсөл I» — бие даалтын ажил", { placeholder: "body" });
s.addText("unegui.mn · 1,323 зар · Машин сургалт · Streamlit вэб апп", { x: 0.8, y: 6.2, w: 11.7, h: 0.5, fontSize: 16, color: C.accent5, margin: 0, isTextBox: true });
s.addNotes("Сайн байцгаана уу. Миний бие даалтын сэдэв бол «Авто машины үнэ таамаглах систем». unegui.mn сайтаас цуглуулсан машины зарын өгөгдөл дээр үнэ таамаглах загвар бүтээж, түүнийгээ вэб апп болгосон.");

// 2 Problem & goal
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Танилцуулга" });
s.addText("Асуудал ба зорилго", { placeholder: "title" });
card(s, 0.6, 1.5, 5.9, 5.1);
s.addText("Асуудал", { x: 0.95, y: 1.75, w: 5.2, h: 0.5, fontSize: 22, bold: true, color: C.accent4, margin: 0, isTextBox: true });
s.addText([
  { text: "Хэрэглэгч зарын үнэ зах зээлийн үнэд нийцэж байгаа эсэхийг мэдэхэд хэцүү", options: { bullet: true, breakLine: true } },
  { text: "Үнэ марк, загвар, он, гүйлт, мотор зэрэг олон хүчин зүйлээс хамаарна", options: { bullet: true, breakLine: true } },
  { text: "Монголын зах зээлд зориулсан нээлттэй үнэлгээний хэрэгсэл бараг байхгүй", options: { bullet: true } },
], { x: 0.95, y: 2.4, w: 5.2, h: 3.9, fontSize: 16, color: C.text2, paraSpaceAfter: 12, valign: "top", margin: 0, isTextBox: true });
card(s, 6.8, 1.5, 5.9, 5.1, C.text1);
s.addText("Зорилго", { x: 7.15, y: 1.75, w: 5.2, h: 0.5, fontSize: 22, bold: true, color: C.accent1, margin: 0, isTextBox: true });
const goals = ["Бодит зарын өгөгдөл цуглуулж цэвэрлэх", "Үнэ таамаглах загваруудыг харьцуулж, шилдгийг сонгох", "Таамаглалыг интервал, тайлбартай гаргах", "Хэрэглэгчид зориулсан вэб апп бүтээх"];
goals.forEach((g, i) => { const y = 2.45 + i * 0.95; numCircle(s, i + 1, 7.15, y, 0.45);
  s.addText(g, { x: 7.8, y: y - 0.1, w: 4.6, h: 0.65, fontSize: 16, color: C.background1, valign: "middle", margin: 0, isTextBox: true }); });
s.addNotes("Машин худалдаж авах, зарах үед тухайн үнэ зөв эсэхийг мэдэхэд хэцүү. Тиймээс бодит зарын өгөгдөл дээр суурилсан, тайлбарлагдахуйц үнэлгээний хэрэгсэл бүтээхийг зорьсон.");

// 3 Data
sec("Өгөгдөл");
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Өгөгдөл" });
s.addText("Өгөгдөл: unegui.mn-ийн машины зарууд", { placeholder: "title" });
[["1,323", "цуглуулсан зар"], ["1,318", "цэвэрлэсний дараах мөр"], ["17", "загварт орсон шинж чанар"], ["Toyota", "хамгийн олон зартай марк"]]
  .forEach(([b, l], i) => stat(s, 0.6 + i * 3.1, 1.45, 2.8, b, l, i === 3 ? C.accent2 : C.accent1, 1.45));
s.addImage({ path: FIG + "02_brands.png", x: 1.15, y: 3.15, w: 11.0, h: 11.0 * 735 / 2084, altText: "Маркаар зарын тоо ба үнийн тархалт" });
s.addNotes("Өгөгдлийг unegui.mn сайтаас цуглуулсан. Нийт 1,323 зар, цэвэрлэсний дараа 1,318 мөр үлдсэн. Toyota, Lexus хамгийн олон зартай. Mercedes-Benz, Land Rover зэрэг маркуудын үнийн тархалт хамгийн өргөн.");

// 4 Cleaning & features
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Өгөгдөл" });
s.addText("Цэвэрлэгээ ба шинж чанар үүсгэх", { placeholder: "title" });
s.addText("Цэвэрлэгээ", { x: 0.6, y: 1.45, w: 5.9, h: 0.5, fontSize: 20, bold: true, color: C.text1, margin: 0, isTextBox: true });
const clean = [["5", "марк тодорхойгүй зар хассан"], ["65", "мянгаар бичсэн гүйлтийг зассан (×1000)"], ["18", "1 сая км-ээс их гүйлтийг хоосон болгосон"], ["EV", "цахилгаан машины мотор = 0, хоосон ангилал = «Тодорхойгүй»"]];
clean.forEach(([n, t], i) => { const y = 2.1 + i * 1.15; card(s, 0.6, y, 5.9, 0.95);
  s.addText(n, { x: 0.8, y, w: 1.1, h: 0.95, fontSize: 26, bold: true, color: C.accent1, valign: "middle", margin: 0, isTextBox: true });
  s.addText(t, { x: 1.95, y, w: 4.4, h: 0.95, fontSize: 15, color: C.text2, valign: "middle", margin: 0, isTextBox: true }); });
s.addText("Шинж чанар", { x: 6.9, y: 1.45, w: 5.8, h: 0.5, fontSize: 20, bold: true, color: C.text1, margin: 0, isTextBox: true });
const feats = [["Нас", "= одоогийн он − үйлдвэрлэсэн он"], ["Монголд байгаа жил", "= одоогийн он − орж ирсэн он"], ["log(гүйлт)", "хазайлтыг багасгах"], ["Марк + Загвар", "Target Encoding (CatBoost-д шууд)"], ["Бусад ангилал", "One-Hot кодчилол"]];
feats.forEach(([a, b], i) => { const y = 2.1 + i * 0.9; numCircle(s, i + 1, 6.9, y + 0.1, 0.45, C.accent2);
  s.addText([{ text: a, options: { bold: true, color: C.text1, breakLine: true } }, { text: b, options: { color: C.text2 } }],
    { x: 7.55, y: y - 0.05, w: 5.1, h: 0.8, fontSize: 15, valign: "middle", margin: 0, isTextBox: true }); });
s.addNotes("Түүхий өгөгдөлд алдаа их байсан: зарим гүйлтийг мянгаар бичсэн, зарим нь бодит бус их утгатай. Эдгээрийг засаж, машины нас, Монголд байгаа жил зэрэг шинэ шинж чанар үүсгэсэн. Марк ба загварыг нэгтгэж Target Encoding хийсэн.");

// 5 Target transform
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Өгөгдөл" });
s.addText("Үнийн тархалт: яагаад log(үнэ)?", { placeholder: "title" });
s.addImage({ path: FIG + "01_price_distribution.png", x: 0.9, y: 1.4, w: 11.5, h: 11.5 * 660 / 1932, altText: "Үнэ ба log(үнэ)-ийн тархалт" });
card(s, 0.6, 5.55, 12.1, 1.15);
s.addText([{ text: "Үнэ хүчтэй баруун тийш хазайлттай ", options: { bold: true, color: C.text1 } },
  { text: "(ихэнх нь 100 сая ₮-өөс доош, цөөн нь 1 тэрбум хүртэл). log хувиргалтын дараа тархалт хэвийн хэлбэртэй болж, загвар хямд ба үнэтэй машиныг ижил харьцангуй алдаагаар сурна.", options: { color: C.text2 } }],
  { x: 0.9, y: 5.55, w: 11.5, h: 1.15, fontSize: 15, valign: "middle", margin: 0, isTextBox: true });
s.addNotes("Үнийн тархалт маш хазайлттай. Тиймээс зорилтот хувьсагчаар log(үнэ)-г авч, таамагласны дараа буцааж хувиргасан. Ингэснээр алдааг хувиар хэмжихэд тохиромжтой болсон.");

// 6 Methodology
sec("Арга зүй");
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Арга зүй" });
s.addText("Арга зүй", { placeholder: "title" });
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
s.addNotes("Загваруудыг давтагдсан K-Fold-оор найдвартай харьцуулсан. Нас, гүйлт өсөхөд үнэ буурах ёстой гэсэн логик дүрмийг monotonic хязгаарлалтаар хэрэгжүүлсэн. Шилдэг гурван бустинг загварыг тааруулж ансамбль болгосон. Мөн үнийн интервал болон SHAP тайлбар гаргасан.");

// 7 Model comparison chart
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Арга зүй" });
s.addText("Загваруудын харьцуулалт", { placeholder: "title" });
s.addImage({ path: FIG + "07_model_comparison.png", x: 1.15, y: 1.35, w: 11.0, h: 11.0 * 705 / 2084, altText: "7 загварын CV R² ба MAPE" });
[["18.1%", "Ансамбль (XGB+LGBM+CatBoost) — CV MAPE хамгийн бага", C.accent1], ["R² ≈ 0.90", "Бустинг загваруудын CV R² (15 үнэлгээний дундаж)", C.accent2], ["~22%", "Шугаман загваруудын MAPE — бустингаас муу", C.accent5]]
  .forEach(([b, l, c], i) => stat(s, 0.6 + i * 4.1, 5.2, 3.8, b, l, c, 1.55));
s.addNotes("Шугаман регрессээс эхлээд бустинг хүртэл 7 алгоритмыг харьцуулсан. Бустинг загварууд илүү сайн байсан бөгөөд XGBoost, LightGBM, CatBoost-ийн ансамбль кросс-валидацид хамгийн бага MAPE буюу 18.1% алдаатай гарсан тул эцсийн загвараар сонгосон.");

// 8 Monotonic
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Арга зүй" });
s.addText("Monotonic хязгаарлалт: логиктой таамаглал", { placeholder: "title" });
s.addImage({ path: FIG + "12_monotonic_demo.png", x: 0.6, y: 1.55, w: 8.0, h: 8.0 * 660 / 1484, altText: "Хязгаарлалттай ба хязгаарлалтгүй XGBoost-ийн гүйлтээс хамаарах үнэ" });
stat(s, 9.0, 1.55, 3.7, "33%", "хязгаарлалтгүй XGBoost-д +20,000 км гүйлт нэмэхэд үнэ ӨССӨН машин", C.accent4, 1.65);
stat(s, 9.0, 3.45, 3.7, "0%", "monotonic загварт ийм зөрчил огт гарахгүй", C.accent3, 1.65);
s.addText("Алдааны өртөг бага: тест MAPE 17.3% → 17.7%", { x: 9.0, y: 5.35, w: 3.7, h: 0.9, fontSize: 14, color: C.text2, margin: 0, valign: "top", isTextBox: true });
s.addText("Жишээ: Toyota Esquire (2017) — гүйлт ихсэх тусам үнэ жигд буурна", { x: 0.6, y: 5.35, w: 8.0, h: 0.5, fontSize: 13, italic: true, color: C.accent5, margin: 0, isTextBox: true });
s.addNotes("Энгийн бустинг загвар зарим үед гүйлт нэмэгдэхэд үнийг өсгөж таамагладаг байсан — тест машинуудын гуравны нэгд ийм алдаа гарсан. Monotonic хязгаарлалт тавьснаар энэ зөрчил бүрэн арилж, нарийвчлал бараг өөрчлөгдөөгүй.");

// 9 Results
sec("Үр дүн");
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Үр дүн" });
s.addText("Үр дүн: тест өгөгдөл дээрх гүйцэтгэл", { placeholder: "title" });
[["17.1%", "дундаж харьцангуй алдаа (MAPE)"], ["11.0%", "медиан харьцангуй алдаа"], ["72%", "зарын таамаглал ±20%-ийн дотор"], ["80.7%", "80%-ийн интервалын бодит хамралт"]]
  .forEach(([b, l], i) => stat(s, 0.6 + i * 3.1, 1.4, 2.8, b, l, i === 3 ? C.accent2 : C.accent1, 1.45));
s.addImage({ path: FIG + "08_actual_vs_pred.png", x: 2.15, y: 3.1, w: 9.0, h: 9.0 * 809 / 2083, altText: "Бодит ба таамагласан үнэ, алдааны тархалт" });
s.addNotes("Тест өгөгдөл дээр дундаж алдаа 17%, медиан алдаа 11% гарсан. Зарын 72% нь бодит үнээсээ 20%-иас бага зөрүүтэй таамаглагдсан. 80%-ийн интервал бодитоор 80.7% хамарсан нь интервал зөв тохируулагдсаныг харуулна. Тест R² 0.75 байгаа нь 200 сая ₮-өөс дээш цөөн үнэтэй машины их алдаанаас болсон — эдгээр сегментэд өгөгдөл цөөн.");

// 10 SHAP
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Үр дүн" });
s.addText("Үнэд юу хамгийн их нөлөөлдөг вэ?", { placeholder: "title" });
s.addImage({ path: FIG + "09_feature_importance.png", x: 0.6, y: 1.4, w: 5.4 * 1334 / 885, h: 5.4, altText: "Шинж чанарын ач холбогдол (SHAP)" });
const top3 = [["Нас", "Машин хуучрах тусам үнэ хамгийн их буурна"], ["Мотор багтаамж", "Том мотортой машин үнэтэй (Land Cruiser, LX)"], ["Марк + Загвар", "Ижил онтой ч загвараас хамаарч үнэ хэд дахин зөрнө"]];
top3.forEach(([a, b], i) => { const y = 1.6 + i * 1.6; numCircle(s, i + 1, 9.1, y, 0.5);
  s.addText([{ text: a, options: { bold: true, color: C.text1, breakLine: true, fontSize: 17 } }, { text: b, options: { color: C.text2 } }],
    { x: 9.75, y: y - 0.1, w: 2.95, h: 1.3, fontSize: 14, valign: "top", margin: 0, isTextBox: true }); });
s.addNotes("SHAP шинжилгээгээр машины нас, мотор багтаамж, марк-загвар гурав үнийг хамгийн их тодорхойлдог нь харагдсан. Гүйлт ч нөлөөтэй боловч нас-тай хүчтэй хамааралтай тул нөлөө нь хуваагдсан. Өнгө, хаалга, хурдны хайрцаг бараг нөлөөгүй.");

// 11 App
sec("Вэб апп");
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Вэб апп" });
s.addText("Streamlit вэб апп", { placeholder: "title" });
s.addImage({ path: FIG + "10_app_screenshot.png", x: 0.6, y: 1.4, w: 5.3 * 1.44, h: 5.3, altText: "Аппын үнэлгээний хуудас", shadow: shadow() });
const appf = [["Зар оруулах", "unegui.mn холбоос эсвэл текстээс талбарыг автоматаар бөглөнө"], ["Үнэ + 80% интервал", "ховор загварт анхааруулга өгнө"], ["Зарын үнэ шалгах", "хямд / зах зээлийн үнэд / үнэтэй"], ["«Үнэ хэрхэн бүрдэв?»", "SHAP waterfall тайлбар"], ["Ижил төстэй зарууд", "гүйлт, оноос хамаарах үнийн муруй"]];
appf.forEach(([a, b], i) => { const y = 1.5 + i * 1.03; numCircle(s, i + 1, 8.65, y + 0.05, 0.42, C.accent2);
  s.addText([{ text: a, options: { bold: true, color: C.text1, breakLine: true } }, { text: b, options: { color: C.text2, fontSize: 13 } }],
    { x: 9.25, y: y - 0.05, w: 3.5, h: 0.95, fontSize: 15, valign: "top", margin: 0, isTextBox: true }); });
s.addNotes("Загварыг Streamlit дээр вэб апп болгосон. Хэрэглэгч машины мэдээллээ оруулахад үнийн таамаглал, 80%-ийн интервал гарна. Зарын үнийг оруулбал хямд эсвэл үнэтэй эсэхийг дүгнэнэ. Мөн үнэ хэрхэн бүрдсэнийг SHAP графикаар, ижил төстэй зарыг холбоостойгоор харуулна. Апп Streamlit Community Cloud дээр үнэгүй байршина.");

// 12 Conclusion
sec("Дүгнэлт");
s = pres.addSlide({ masterName: "END_DARK", sectionTitle: "Дүгнэлт" });
s.addText("Дүгнэлт ба цаашдын ажил", { placeholder: "title" });
const concl = [["Бодит өгөгдөл", "1,318 зарын цэвэр өгөгдлийн сан бүрдүүлсэн"], ["Найдвартай загвар", "Ансамбль: медиан алдаа 11%, зарын 72% нь ±20% дотор"], ["Логиктой, тайлбартай", "Monotonic дүрэм, conformal интервал, SHAP тайлбар"], ["Хэрэглэхэд бэлэн", "Streamlit апп, pytest тест, CI/CD тохиргоо"]];
concl.forEach(([a, b], i) => { const y = 1.55 + i * 1.2; numCircle(s, i + 1, 0.6, y, 0.5);
  s.addText([{ text: a, options: { bold: true, color: C.background1, breakLine: true, fontSize: 18 } }, { text: b, options: { color: C.accent5 } }],
    { x: 1.3, y: y - 0.1, w: 5.6, h: 1.05, fontSize: 15, valign: "top", margin: 0, isTextBox: true }); });
card(s, 7.4, 1.45, 5.3, 4.9, C.text2);
s.addText("Цаашид", { x: 7.75, y: 1.7, w: 4.6, h: 0.5, fontSize: 20, bold: true, color: C.accent1, margin: 0, isTextBox: true });
s.addText([
  { text: "Өгөгдлийг тогтмол шинэчилж, хэмжээг нэмэгдүүлэх", options: { bullet: true, breakLine: true } },
  { text: "200 сая ₮-өөс дээш үнэтэй машины нарийвчлалыг сайжруулах", options: { bullet: true, breakLine: true } },
  { text: "Машины зураг, тайлбар текстийг шинж чанар болгох", options: { bullet: true, breakLine: true } },
  { text: "Үнийн цаг хугацааны өөрчлөлтийг тооцох", options: { bullet: true } },
], { x: 7.75, y: 2.35, w: 4.6, h: 3.8, fontSize: 15, color: C.background1, paraSpaceAfter: 12, valign: "top", margin: 0, isTextBox: true });
s.addText("Анхаарал хандуулсанд баярлалаа!", { x: 0.6, y: 6.55, w: 12.1, h: 0.5, fontSize: 18, bold: true, color: C.accent1, margin: 0, isTextBox: true });
s.addNotes("Дүгнэхэд: бодит зарын өгөгдөл цуглуулж, логиктой, тайлбарлагдахуйц загвар бүтээж, хэрэглэхэд бэлэн апп болгосон. Цаашид өгөгдлийг нэмэх, үнэтэй машины таамаглалыг сайжруулах шаардлагатай. Анхаарал хандуулсанд баярлалаа, асуулт байвал хариулъя.");

(async () => { await pres.writeFile({ fileName: OUT }); await applyTheme(OUT, THEME); console.log("ok"); })();
