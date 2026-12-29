"use client";
import { useEffect, useId, useMemo, useRef, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from "react";
import { CARS, clip, OPTIONS } from "@/lib/cars";
import { words, useWords } from "@/lib/i18n";
import type { CarInfo, Choice } from "@/lib/types";

type SliderProps = { label: string; hideLabel?: boolean; value: number; min: number; max: number; step?: number; show: string; onChange: (v: number) => void };
export function Slider({ label, hideLabel, value, min, max, step = 1, show, onChange }: SliderProps) {
  const id = useId();
  const at = max > min ? (clip(value - min, 0, max - min) / (max - min)) * 100 : 0;
  return (
    <div className="field">
      {!hideLabel && <div className="cap"><label htmlFor={id}>{label}</label><output htmlFor={id}>{show}</output></div>}
      <input id={id} className="range" type="range" {...{ min, max, step }} value={clip(value, min, max)} aria-label={hideLabel ? label : undefined}
        aria-valuetext={show} style={{ "--at": at } as CSSProperties} onChange={(e) => onChange(Number(e.target.value))} />
    </div>
  );
}

type NumberProps = {
  label: string; value: number | null; min: number; max: number; step: number; digits?: number; placeholder?: string; help?: string;
  onChange: (v: number | null) => void; optional?: boolean;
};
/** Тоог шууд бичих талбар. Бичиж байх үед текстийг нь өөрчлөхгүй, гарахад нь цэгцэлнэ. */
export function NumberBox({ label, value, min, max, step, digits = 0, placeholder, help, onChange, optional }: NumberProps) {
  const { t } = useWords();
  const id = useId();
  const [draft, setDraft] = useState<string | null>(null);
  const shown = value === null ? "" : value.toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: digits });
  const typed = (text: string) => {
    setDraft(text);
    // "2,5" → 2.5; бүхэл тоонд "170,000", "170 000" хоёулаа зөв
    const clean = digits ? text.replace(/\s/g, "").replace(/,(?=\d{3}(\D|$))/g, "").replace(",", ".") : text.replace(/\D/g, "");
    const v = Number(clean);
    if (!clean) { if (optional) onChange(null); return; }
    if (Number.isFinite(v) && (v > 0 || !optional)) onChange(clip(Number(v.toFixed(digits)), min, max));
  };
  const move = (by: number) => {
    setDraft(null);
    onChange(Number(clip((value ?? 0) + by, min, max).toFixed(digits)));
  };
  return (
    <div className="field">
      <div className="cap"><label htmlFor={id}>{label}</label></div>
      <div className="num-box">
        <input id={id} type="text" inputMode={digits ? "decimal" : "numeric"} autoComplete="off" value={draft ?? shown} placeholder={placeholder}
          aria-describedby={help ? `${id}h` : undefined} onChange={(e) => typed(e.target.value)} onBlur={() => setDraft(null)}
          onKeyDown={(e) => { if (e.key === "Enter") setDraft(null); }} />
        <button type="button" aria-label={t(`${label}: хасах`, `${label}: decrease`)} onClick={() => move(-step)}>−</button>
        <button type="button" aria-label={t(`${label}: нэмэх`, `${label}: increase`)} onClick={() => move(step)}>+</button>
      </div>
      {help && <div className="help" id={`${id}h`}>{help}</div>}
    </div>
  );
}

export function Toggle({ label, value, names, onChange }: { label: string; value: boolean; names: [no: string, yes: string]; onChange: (v: boolean) => void }) {
  const name = useId();
  return (
    <fieldset className="field">
      <legend className="cap" style={{ marginBottom: 7 }}>{label}</legend>
      <div className="pick">
        {names.map((text, i) => (
          <label key={i}><input type="radio" name={name} checked={value === !!i} onChange={() => onChange(!!i)} />{text}</label>
        ))}
      </div>
    </fieldset>
  );
}

export function Select({ label, field, value, onChange }: { label: string; field: Choice; value: string; onChange: (v: string) => void }) {
  const { val } = useWords();
  const id = useId();
  return (
    <div className="field">
      <div className="cap"><label htmlFor={id}>{label}</label></div>
      <select id={id} className="box" value={value} onChange={(e) => onChange(e.target.value)}>
        {OPTIONS[field].map((o) => <option key={o} value={o}>{val(o)}</option>)}
      </select>
    </div>
  );
}

const SEARCH = CARS.map((c) => `${words("mn").label(c)} ${words("en").label(c)}`.toLowerCase());

/** Машин хайх талбар: бичих, сумаар явах, Enter дарах, хуруугаар сонгох. */
export function CarSearch({ label, hideLabel, value, onPick }: { label: string; hideLabel?: boolean; value?: { brand: string; model: string }; onPick: (c: CarInfo) => void }) {
  const w = useWords();
  const id = useId();
  const input = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState<string | null>(null); // null = хаалттай
  const [at, setAt] = useState(0);
  const open = query !== null;
  const found = useMemo(() => {
    const parts = (query ?? "").toLowerCase().split(/\s+/).filter(Boolean);
    return CARS.filter((_, i) => parts.every((p) => SEARCH[i].includes(p))).slice(0, 60);
  }, [query]);
  // Удаан холболт дээр код ачаалагдахаас өмнө бичсэн үгийг авч үлдэнэ: эс бөгөөс Enter жагсаалтын эхний машиныг сонгоно
  const name = value ? w.label(value) : "";
  const typed = () => { const v = input.current?.value ?? ""; return v === name ? "" : v; };
  useEffect(() => { if (typed()) setQuery(typed()); }, []); // зөвхөн эхний ачаалалтад
  const pick = (c?: CarInfo) => {
    if (!c) return;
    setQuery(null);
    input.current?.blur();
    onPick(c);
  };
  const focusRow = (i: number) => {
    setAt(i);
    document.getElementById(`${id}-${i}`)?.scrollIntoView({ block: "nearest" });
  };
  const keys = (e: KeyboardEvent) => {
    if (e.key === "Escape") return setQuery(null);
    if (e.key === "Enter") { e.preventDefault(); return open ? pick(found[at]) : setQuery(""); }
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    if (!open) return setQuery("");
    if (found.length) focusRow((at + (e.key === "ArrowDown" ? 1 : -1) + found.length) % found.length);
  };
  return (
    <div className="field">
      <label htmlFor={id} className={hideLabel ? "sr" : "cap"}>{label}</label>
      <div className="combo">
        <input ref={input} id={id} className="box" type="text" role="combobox" autoComplete="off" aria-expanded={open} aria-controls={`${id}l`} aria-autocomplete="list"
          aria-activedescendant={open && found.length ? `${id}-${at}` : undefined} value={query ?? name}
          placeholder={value ? w.label(value) : w.t("Нэрийг нь бичнэ үү, жишээ нь Prius", "Type its name, for example Prius")}
          onFocus={() => { setQuery(typed()); setAt(0); }} onClick={() => { if (!open) setQuery(""); }} onBlur={() => setQuery(null)}
          onChange={(e) => { setQuery(e.target.value); setAt(0); }} onKeyDown={keys} />
        {open && (
          // mousedown-г зогсооно: эс бөгөөс талбар blur болж жагсаалт сонголтоос өмнө хаагдана
          <ul id={`${id}l`} role="listbox" aria-label={label} onMouseDown={(e) => e.preventDefault()}>
            {found.map((c, i) => (
              <li key={`${c.brand}|${c.model}`} id={`${id}-${i}`} role="option" aria-selected={i === at} onMouseMove={() => { if (i !== at) setAt(i); }} onClick={() => pick(c)}>
                {w.label(c)}<span>{w.t(`${c.n} зар`, `${c.n} ${c.n === 1 ? "ad" : "ads"}`)}</span>
              </li>
            ))}
            {!found.length && <li className="none">{w.t("Ийм машин олдсонгүй. Брэндийг нь бичиж үзээрэй.", "No such car. Try typing the brand.")}</li>}
          </ul>
        )}
      </div>
    </div>
  );
}

export const Fold = ({ title, children, onToggle }: { title: string; children: ReactNode; onToggle?: (open: boolean) => void }) => (
  <details className="fold" onToggle={(e) => onToggle?.(e.currentTarget.open)}><summary>{title}</summary><div>{children}</div></details>
);
