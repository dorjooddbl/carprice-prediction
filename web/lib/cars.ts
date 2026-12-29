import raw from "@/data/meta.json";
import { VALUES_EN, words, type Words } from "./i18n-core";
import { CHOICES, type Car, type CarInfo, type Choice, type Lang, type Meta, type Range, type Theme } from "./types";

export const meta = raw as unknown as Meta;
export const { thisYear: THIS_YEAR, maxKm: MAX_KM, options: OPTIONS, cars: CARS } = meta;
export const MAX_ASK = 3000; // сая ₮
export const POPULAR = CARS.filter((c) => c.model !== "Бусад").slice(0, 8);
/** Загварын түгээмэл утга мэдэгдэхгүй үед хэрэглэх утга */
export const FALLBACK: Partial<Record<Choice, string>> = {
  fuel: "Бензин", drive: "Урдаа FWD", body: "Суудлын тэрэг", steering: "Буруу", gearbox: "Автомат", color: "Цагаан",
  condition: "Тодорхойгүй", leasing: "Тодорхойгүй", city: "Улаанбаатар", district: "Хан-Уул",
};

export const clip = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
export const sameModel = (a: { brand: string; model: string }, b: { brand: string; model: string }) => a.brand === b.brand && a.model === b.model;
export const findCar = (brand?: string, model?: string) => CARS.find((c) => c.brand === brand && c.model === model);

/** Машины хуудасны хаяг: BMW 3-сери → bmw-3-series */
export const slug = (c: { brand: string; model: string }) => words("en").label(c).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
export const hasPage = (c: { model: string }) => c.model !== "Бусад";

/** Загварын түгээмэл утгаар бөглөсөн машин; known нь зар, холбоосоос уншсан утгууд */
export function newCar(info: CarInfo, known: Partial<Car> = {}): Car {
  const given = Object.fromEntries(Object.entries(known).filter(([, v]) => v !== undefined && v !== null));
  const car: Car = {
    ...info.usual, year: info.year, import_year: THIS_YEAR, mileage: info.mileage, ...given, brand: info.brand, model: info.model,
  };
  car.year = clip(Math.trunc(car.year), 1990, THIS_YEAR);
  car.import_year = clip(Math.trunc(car.import_year), car.year, THIS_YEAR);
  car.mileage = clip(Math.trunc(car.mileage), 0, MAX_KM);
  return car;
}

export function yearSpan(info: CarInfo | undefined, year: number): [number, number] {
  const [lo, hi] = info?.years ?? [year, year];
  return [Math.max(Math.min(lo, year) - 3, 1990), Math.min(Math.max(hi, year) + 3, THIS_YEAR)];
}

export type Verdict = "good" | "fair" | "bad";
export const judge = (ask: number, r: Pick<Range, "low" | "high">): Verdict => (ask < r.low ? "good" : ask > r.high ? "bad" : "fair");
const BODY: Record<string, string> = { "Жийп": "suv", "Гэр бүлийн": "family" };
export const shape = (car: Car) => BODY[car.body ?? ""] ?? "sedan";

// ------------------------------------------------------------ Хуваалцах холбоос (Streamlit хувилбарынхтай ижил бүтэцтэй)
export function carQuery(car: Car, ask: number | null) {
  const usual = findCar(car.brand, car.model)?.usual ?? {};
  const q = new URLSearchParams({
    brand: car.brand, model: car.model, year: `${car.year}`, import: `${car.import_year}`, km: `${car.mileage}`,
  });
  if (ask) q.set("ask", `${ask / 1e6}`);
  for (const f of CHOICES) {
    const v = car[f];
    if (v && OPTIONS[f].includes(v) && v !== (usual[f] ?? FALLBACK[f])) q.set(f, VALUES_EN[v] ?? v);
  }
  for (const f of ["engine", "doors"] as const) if (car[f] !== undefined && car[f] !== usual[f]) q.set(f, `${car[f]}`);
  return q;
}

export type Query = Record<string, string | string[] | undefined>;
/** Табууд хаягийн мөрөнд ямар нэртэй вэ */
export const TABS = ["price", "compare", "deals", "about", "saved"] as const;
export type Start = { lang: Lang; theme: Theme; tab: number; car: Car | null; ask: number | null };

/** Хэл, горимыг холбоос дагуулж явна */
export function withLook(path: string, lang: Lang, theme: Theme, q = new URLSearchParams()) {
  if (lang === "en") q.set("lang", "en");
  if (theme === "light") q.set("theme", "light");
  return q.size ? `${path}?${q}` : path;
}

/** Холбоосны утгуудыг уншина. Буруу утгыг үл тоомсорлоно. */
export function readQuery(q: Query): Start {
  const one = (k: string) => (typeof q[k] === "string" ? (q[k] as string) : undefined);
  const num = (k: string, lo: number, hi: number) => {
    const s = one(k)?.trim();
    const v = s ? Number(s) : NaN;
    return Number.isFinite(v) ? clip(v, lo, hi) : undefined;
  };
  const start: Start = { lang: one("lang") === "en" ? "en" : "mn", theme: one("theme") === "light" ? "light" : "dark",
    tab: Math.max(0, TABS.findIndex((x) => x === one("tab"))), car: null, ask: null };
  const info = findCar(one("brand"), one("model"));
  if (!info) return start;
  const known: Partial<Car> = {
    year: num("year", 1990, THIS_YEAR), import_year: num("import", 1990, THIS_YEAR), mileage: num("km", 0, MAX_KM),
    engine: num("engine", 0, 8), doors: num("doors", 2, 6),
  };
  for (const f of CHOICES) known[f] = OPTIONS[f].find((v) => one(f) !== undefined && (one(f) === v || one(f) === VALUES_EN[v]));
  const ask = num("ask", 0.1, MAX_ASK);
  return { ...start, car: newCar(info, known), ask: ask ? ask * 1e6 : null };
}

// ------------------------------------------------------------ Загварын шинж чанарыг энгийн үгээр
export function feature(name: string, car: Car, w: Words): [name: string, detail: string] {
  const { t, val } = w;
  const age = THIS_YEAR - car.year, here = THIS_YEAR - car.import_year;
  const years = (n: number) => t(`${n} жил`, `${n} year${n === 1 ? "" : "s"}`);
  const all: Record<string, [string, string]> = {
    "Нас": [t("Машины нас", "Age"), age ? years(age) : t("шинэ", "new")],
    "Марк+Загвар": [t("Загвар", "Model"), w.label(car)],
    "Марк": [t("Брэнд", "Brand"), car.brand],
    "Гүйлт": [t("Гүйлт", "Mileage"), w.km(car.mileage)],
    "Монголд байгаа жил": [t("Монголд унасан хугацаа", "Time driven in Mongolia"), here ? years(here) : t("унаагүй", "none")],
    "Мотор багтаамж": [t("Моторын хэмжээ", "Engine size"), car.engine ? `${car.engine.toFixed(1)} ${t("л", "L")}` : ""],
    "Төрөл": [t("Кузов", "Body type"), val(car.body)],
    "Хөтлөгч": [t("Хөтлөгч", "Drivetrain"), val(car.drive)],
    "Түлш": [t("Түлш", "Fuel"), val(car.fuel)],
    "Хүрд": [t("Хүрд", "Steering"), val(car.steering)],
    "Нөхцөл": [t("Нөхцөл", "Condition"), val(car.condition)],
    "Лизинг": [t("Лизинг", "Leasing"), val(car.leasing)],
    "Байршил": [t("Байршил", "Location"), val(car.city)],
    "Гадна өнгө": [t("Гадна өнгө", "Colour"), val(car.color)],
    "Дотор өнгө": [t("Дотор өнгө", "Interior colour"), val(car.interior)],
    "Хурдны хайрцаг": [t("Хурдны хайрцаг", "Gearbox"), val(car.gearbox)],
    "Хаалга": [t("Хаалга", "Doors"), ""],
    "Бусад шинж чанар": [t("Бусад бүх зүйл", "Everything else"), ""],
  };
  return all[name] ?? [name, ""];
}
