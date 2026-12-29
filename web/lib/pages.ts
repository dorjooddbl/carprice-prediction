import "server-only";
import raw from "@/data/pages.json";
import { CARS, slug } from "./cars";
import type { Ad, CarInfo } from "./types";

/** Он, гүйлт, тооцсон үнэ, хүрээний доод, дээд */
export type YearRow = [year: number, km: number, price: number, low: number, high: number];
type Page = { years: YearRow[]; ads: Ad[] };
const PAGES = raw as unknown as Record<string, Page>;
export const pageOf = (c: CarInfo): Page | undefined => PAGES[`${c.brand} ${c.model}`];
/** Өөрийн хуудастай загварууд («Бусад» гэдэг нь олон өөр машины холимог тул хуудасгүй) */
export const PAGE_CARS = CARS.filter(pageOf);
const BY_SLUG = new Map(PAGE_CARS.map((c) => [slug(c), c]));
export const carBySlug = (s: string) => BY_SLUG.get(s);
/** 1–2 зартай загварын үнэ баримжаа төдий тул хайлтын системд санал болгохгүй */
export const SOLID = 3;
