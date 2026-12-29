"use client";
import { useState } from "react";
import { useApi } from "@/lib/api";
import { judge } from "@/lib/cars";
import { useWords } from "@/lib/i18n";
import { useSaved } from "@/lib/saved";
import type { Car, Range } from "@/lib/types";
import { Mark } from "./frame";
import { Waiting } from "./price-tab";
import { Panel } from "./scene";

export function SaveButton({ car, ask }: { car: Car; ask: number | null }) {
  const { t } = useWords();
  const { has, toggle } = useSaved();
  const on = has(car, ask);
  return <button className="btn" aria-pressed={on} onClick={() => toggle(car, ask)}><Mark on={on} />{on ? t("Хадгалсан", "Saved") : t("Хадгалах", "Save")}</button>;
}

type Props = { active: boolean; open: (car: Car, ask: number | null) => void; compare: (a: Car, b: Car) => void; start: () => void };
/** Хадгалсан машинууд: одоогийн үнэ, дүгнэлт, хоёрыг нь сонгож харьцуулах */
export function SavedCars({ active, open, compare, start }: Props) {
  const { t, title, km, mil, span } = useWords();
  const { list, toggle } = useSaved();
  const [picked, setPicked] = useState<string[]>([]);
  const api = useApi<{ prices: Range[] }, { cars: Car[] }>("prices", active && list.length ? { cars: list.map((x) => x.car) } : null);
  if (!list.length) {
    return (
      <Panel>
        <h2>{t("Хадгалсан машин алга", "No saved cars yet")}</h2>
        <p className="note">{t("Машины үнийг хараад «Хадгалах» дарвал энд цуглана. Бүртгэл хэрэггүй, зөвхөн энэ хөтчид хадгалагдана.", "Check a car's price and press “Save” to collect it here. No sign-up: it stays in this browser only.")}</p>
        <div><button className="btn main" onClick={start}>{t("Машины үнэ мэдэх", "Check a car")}</button></div>
      </Panel>
    );
  }
  // Устгасан машин түр зуур хуучин хариутай зөрөхөөс сэргийлж машинаар нь тааруулна
  const priceOf = (car: Car) => {
    const i = api.for?.cars.findIndex((c) => JSON.stringify(c) === JSON.stringify(car)) ?? -1;
    return i < 0 ? undefined : api.data?.prices[i];
  };
  const two = list.length === 2 ? list : list.filter((x) => picked.includes(x.id));
  const pick = (id: string) => setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p.filter((x) => list.some((y) => y.id === x)), id].slice(-2)));
  return (
    <>
      <h2>{t("Хадгалсан машинууд", "Saved cars")}</h2>
      <p className="note">{list.length > 2 ? t("Харьцуулах хоёр машинаа тэмдэглээрэй.", "Tick two cars to compare them.") : t("Зөвхөн энэ хөтчид хадгалагдана.", "Kept in this browser only.")}</p>
      {api.failed && <Waiting {...api} />}
      <ul className="saved">
        {list.map(({ id, car, ask }) => {
          const r = priceOf(car), kind = r && ask !== null ? judge(ask, r) : null;
          return (
            <li key={id}>
              <button className="open" onClick={() => open(car, ask)}>
                <span className="name">{title(car)}, {km(car.mileage)}</span>
                <b>{r ? mil(r.price) : "…"}</b>
                <span className="m">{r ? span(r) : ""}</span>
              </button>
              {kind && <span className={`tag ${kind}`}>{t("Зарын үнэ", "Asking price")} {mil(ask!)}: {{ good: t("хямд", "good price"), fair: t("боломжийн", "fair"), bad: t("үнэтэй", "expensive") }[kind]}</span>}
              <div className="acts">
                {list.length > 2 && <label><input type="checkbox" checked={picked.includes(id)} onChange={() => pick(id)} />{t("Харьцуулах", "Compare")}</label>}
                <button onClick={() => toggle(car, ask)} aria-label={t(`${title(car)}: хасах`, `Remove ${title(car)}`)}>{t("Хасах", "Remove")}</button>
              </div>
            </li>
          );
        })}
      </ul>
      {list.length > 1 && <div><button className="btn main" disabled={two.length !== 2} onClick={() => compare(two[0].car, two[1].car)}>{t("Хоёрыг харьцуулах", "Compare the two")}</button></div>}
    </>
  );
}
