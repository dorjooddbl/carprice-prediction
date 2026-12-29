"use client";
import { useMemo, useSyncExternalStore } from "react";
import { carQuery, readQuery } from "./cars";
import type { Car } from "./types";

// Хадгалсан машинууд зөвхөн энэ хөтчид, хуваалцах холбоостой ижил бичлэгээр хадгалагдана
const KEY = "takh-saved";
const LIMIT = 30; // API нэг хүсэлтэд 30 машин хүлээж авна
export type Saved = { id: string; car: Car; ask: number | null };

let memory = "[]"; // хөтөч хадгалахыг хориглосон үед
const listeners = new Set<() => void>();
const read = () => { try { return localStorage.getItem(KEY) ?? "[]"; } catch { return memory; } };
const write = (ids: string[]) => {
  memory = JSON.stringify(ids);
  try { localStorage.setItem(KEY, memory); } catch { /* санах ойд үлдэнэ */ }
  listeners.forEach((f) => f());
};
const watch = (f: () => void) => {
  listeners.add(f);
  window.addEventListener("storage", f);
  return () => { listeners.delete(f); window.removeEventListener("storage", f); };
};

function parse(raw: string): Saved[] {
  let ids: unknown;
  try { ids = JSON.parse(raw); } catch { return []; }
  if (!Array.isArray(ids)) return [];
  return ids.filter((id): id is string => typeof id === "string").flatMap((id) => {
    const { car, ask } = readQuery(Object.fromEntries(new URLSearchParams(id)));
    return car ? [{ id, car, ask }] : [];
  }).slice(0, LIMIT);
}

export function useSaved() {
  const raw = useSyncExternalStore(watch, read, () => "[]");
  const list = useMemo(() => parse(raw), [raw]);
  return {
    list,
    has: (car: Car, ask: number | null) => list.some((x) => x.id === `${carQuery(car, ask)}`),
    toggle: (car: Car, ask: number | null) => {
      const id = `${carQuery(car, ask)}`, ids = parse(read()).map((x) => x.id);
      write(ids.includes(id) ? ids.filter((x) => x !== id) : [id, ...ids].slice(0, LIMIT));
    },
  };
}
