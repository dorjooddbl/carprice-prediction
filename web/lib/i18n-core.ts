import type { Car, Lang, Range } from "./types";

/** Өгөгдөл дэх монгол утгуудын англи орчуулга */
export const VALUES_EN: Record<string, string> = {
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
};

const fixed = (x: number, digits: number) => x.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
export const int = (x: number) => fixed(x, 0);
/** Хүн уншихад амар: 25.3 сая, харин 100 саяас дээш бол бүхлээр */
export const millions = (x: number) => fixed(x / 1e6, x / 1e6 >= 100 ? 0 : 1);

export function words(lang: Lang) {
  const en = lang === "en";
  const t = <T,>(mn: T, eng: T): T => (en ? eng : mn);
  const val = (v = "") =>
    !en ? v : v.endsWith("Бусад") ? "Other" : (VALUES_EN[v] ?? v.replace("-сери", " Series").replace("-класс", "-Class"));
  const label = (c: { brand: string; model: string }) =>
    c.model.includes("Бусад") ? `${c.brand} ${t("(бусад загвар)", "(other model)")}` : `${c.brand} ${val(c.model)}`;
  return {
    lang, t, val, label,
    title: (c: Car) => `${label(c)}, ${c.year}${t(" он", "")}`,
    km: (x: number) => `${int(x)} ${t("км", "km")}`,
    mil: (x: number) => t(`${millions(x)} сая ₮`, `₮${millions(x)}M`),
    span: (r: Range) => t(`${millions(r.low)}–${millions(r.high)} сая ₮`, `₮${millions(r.low)}–${millions(r.high)}M`),
  };
}
export type Words = ReturnType<typeof words>;
