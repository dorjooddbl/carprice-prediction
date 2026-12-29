"use client";
import { useState } from "react";
import { clip, FALLBACK, findCar, MAX_ASK, MAX_KM, OPTIONS, THIS_YEAR, yearSpan } from "@/lib/cars";
import { useWords } from "@/lib/i18n";
import type { Car, Choice } from "@/lib/types";
import { NumberBox, Select, Slider, Toggle } from "./inputs";

type Props = { car: Car; onChange: (car: Car) => void };

/** Он, гүйлт, Монголд унасан эсэх */
export function Usage({ car, onChange }: Props) {
  const { t } = useWords();
  // Хүрээ нь эхний оноос хамаарна: гулсуулах явцад өөрчлөгдөж болохгүй
  const [[lo, hi]] = useState(() => yearSpan(findCar(car.brand, car.model), car.year));
  const used = car.import_year < THIS_YEAR;
  const setYear = (year: number) =>
    onChange({ ...car, year, import_year: used && year < THIS_YEAR ? Math.max(car.import_year, year) : THIS_YEAR });
  const shortKm = car.mileage > 0 && car.mileage < 1000 && car.year <= THIS_YEAR - 3;
  return (
    <>
      {lo < hi && <Slider label={t("Хэдэн онд үйлдвэрлэсэн бэ?", "What year was it made?")} value={car.year} min={lo} max={hi} show={`${car.year}`} onChange={setYear} />}
      <div className="field">
        <NumberBox label={t("Хэдэн км явсан бэ?", "How far has it been driven? (km)")} value={car.mileage} min={0} max={MAX_KM} step={5000}
          onChange={(v) => onChange({ ...car, mileage: v ?? 0 })} />
        <Slider hideLabel label={t("Гүйлт, мянган км", "Mileage, thousand km")} value={Math.round(car.mileage / 5000) * 5} min={0} max={500} step={5}
          show={t(`${Math.round(car.mileage / 1000)} мянган км`, `${Math.round(car.mileage / 1000)} thousand km`)} onChange={(v) => onChange({ ...car, mileage: v * 1000 })} />
        {shortKm && <p className="note" role="status">{t(`${car.mileage} мянган км гэж бичих гэсэн бол ${car.mileage * 1000} гэж оруулаарай.`, `If you meant ${car.mileage} thousand km, enter ${car.mileage * 1000}.`)}</p>}
      </div>
      {car.year < THIS_YEAR && (
        <Toggle label={t("Монголд унаж байсан уу?", "Has it been driven in Mongolia?")} value={used}
          names={[t("Үгүй, шинэ орж ирсэн", "No, newly imported"), t("Тийм", "Yes")]}
          onChange={(yes) => onChange({ ...car, import_year: yes ? clip(THIS_YEAR - 3, car.year, THIS_YEAR - 1) : THIS_YEAR })} />
      )}
      {used && car.year < THIS_YEAR - 1 && (
        <Slider label={t("Хэдэн онд Монголд орж ирсэн бэ?", "What year was it imported?")} value={car.import_year} min={car.year} max={THIS_YEAR - 1}
          show={`${car.import_year}`} onChange={(v) => onChange({ ...car, import_year: v })} />
      )}
    </>
  );
}

export function AskPrice({ ask, onChange }: { ask: number | null; onChange: (v: number | null) => void }) {
  const { t } = useWords();
  return (
    <NumberBox optional label={t("Хэдээр зарж байна вэ? (сая ₮)", "What is the asking price? (million ₮)")} value={ask === null ? null : ask / 1e6} min={0.1} max={MAX_ASK}
      step={1} digits={1} placeholder={t("Мэдэхгүй бол хоосон", "Optional")}
      help={t("32 сая төгрөг бол 32 гэж бичнэ. Оруулбал хямд, үнэтэйг нь хэлнэ.", "For ₮32 million, type 32. We will tell you if it is cheap or expensive.")}
      onChange={(v) => onChange(v === null ? null : Math.round(v * 1e6))} />
  );
}

/** Мотор, хөтлөгч зэрэг нарийн үзүүлэлт */
export function SpecsForm({ car, onChange }: Props) {
  const { t } = useWords();
  const names: [Choice, string][] = [
    ["fuel", t("Түлш", "Fuel")], ["drive", t("Хөтлөгч", "Drivetrain")], ["body", t("Төрөл", "Body type")], ["steering", t("Хүрд", "Steering")],
    ["gearbox", t("Хурдны хайрцаг", "Gearbox")], ["color", t("Гадна өнгө", "Colour")], ["condition", t("Нөхцөл", "Condition")],
    ["leasing", t("Лизинг", "Leasing")], ["city", t("Хот, аймаг", "City or province")],
  ];
  const current = (f: Choice) => (car[f] && OPTIONS[f].includes(car[f]!) ? car[f]! : (FALLBACK[f] ?? OPTIONS[f][0]));
  const set = (f: Choice, v: string) => {
    const next: Car = { ...car, [f]: v };
    if (f === "city") next.district = v === "Улаанбаатар" ? FALLBACK.district : "Хөдөө орон нутаг"; // дүүрэг зөвхөн УБ-д утгатай
    onChange(next);
  };
  return (
    <>
      <p className="note">{t("Энэ загварын түгээмэл утгаар бөглөсөн.", "Filled with the usual values for this model.")}</p>
      {car.fuel !== "Цахилгаан" && (
        <NumberBox label={t("Мотор (литр)", "Engine (litres)")} value={car.engine ?? 2} min={0} max={8} step={0.1} digits={1} onChange={(v) => onChange({ ...car, engine: v ?? 2 })} />
      )}
      {names.map(([f, label]) => <Select key={f} field={f} label={label} value={current(f)} onChange={(v) => set(f, v)} />)}
    </>
  );
}
