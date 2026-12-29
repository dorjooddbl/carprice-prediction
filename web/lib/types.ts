export type Lang = "mn" | "en";
export type Theme = "dark" | "light";
export const CHOICES = ["fuel", "drive", "body", "steering", "gearbox", "color", "interior", "condition", "leasing", "city", "district"] as const;
export type Choice = (typeof CHOICES)[number];
export type Specs = Partial<Record<Choice, string>> & { engine?: number; doors?: number };
export type Car = Specs & { brand: string; model: string; year: number; import_year: number; mileage: number };
export type CarInfo = { brand: string; model: string; n: number; year: number; mileage: number; years: number[]; usual: Specs };
export type Range = { price: number; low: number; high: number };
export type Ad = { brand: string; model: string; year: number; mileage: number | null; price: number; pred: number; low: number; high: number; url: string };
export type Part = [name: string, amount: number];
export type Level = "Өндөр" | "Дунд" | "Бага";
export type PriceResult = Range & {
  base: number; parts: Part[]; similar: Ad[]; curve: [km: number, price: number][];
  reliability: { n: number; level: Level; median_ape: number };
};
export type CompareResult = { prices: Range[]; parts: Part[] };
type Row = [string, number, number, number, number];
export type Meta = {
  thisYear: number; maxKm: number; options: Record<Choice, string[]>; cars: CarInfo[]; deals: Ad[];
  metrics: {
    within20: number; medianApe: number; rows: number; r2: number; mape: number; coverage: number; cvR2: number; cvMape: number;
    levels: Record<Level, number>; tuned: Row[]; baseline: Row[];
  };
};
