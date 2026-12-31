"use client";
import { useEffect, useMemo, type ReactNode, type Ref } from "react";
import { wake } from "@/lib/api";
import { withLook } from "@/lib/cars";
import { words, WordsProvider } from "@/lib/i18n";
import { useSaved } from "@/lib/saved";
import type { Lang, Theme } from "@/lib/types";

const icon = { width: 20, height: 20, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 2, strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": true } as const;
const Sun = () => <svg {...icon}><circle cx="12" cy="12" r="4.5" /><path d="M12 2v2.5M12 19.500V22M2 12h2.500M19.5 12H22M4.9 4.900l1.8 1.800M17.3 17.300l1.8 1.800M4.9 19.100l1.8-1.800M17.3 6.700l1.8-1.8" /></svg>;
const Moon = () => <svg {...icon}><path d="M20 14.500A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.500Z" /></svg>;
export const Mark = ({ on = false }: { on?: boolean }) => <svg {...icon} fill={on ? "currentColor" : "none"}><path d="M6 3.500h12v17l-6-4.500-6 4.500Z" /></svg>;

// Үндсэн дөрвөн цэсний дүрс, зөвхөн утсан дээр харагдана: үнийн шошго, хоёр тийш сум, хувь, мэдээлэл
const TAB_ICONS = [
  <><path d="M12.500 3H20a1 1 0 0 1 1 1v7.500L11.500 21 3 12.500Z" /><circle cx="16.500" cy="7.500" r="1.300" /></>,
  <path d="M4 8h15M15 4l4 4-4 4M20 16H5M9 12l-4 4 4 4" />,
  <><path d="M19 5 5 19" /><circle cx="7.500" cy="7.500" r="2.500" /><circle cx="16.500" cy="16.500" r="2.500" /></>,
  <><circle cx="12" cy="12" r="9" /><path d="M12 11v5.500M12 7.500v.01" /></>,
];
export const TabIcon = ({ i }: { i: number }) => <svg {...icon} width={24} height={24}>{TAB_ICONS[i]}</svg>;

type Look = { lang: Lang; theme: Theme; setLang: (l: Lang) => void; setTheme: (t: Theme) => void };
type Props = Look & { nav: ReactNode; children: ReactNode; top?: Ref<HTMLDivElement>; home?: boolean; onSaved?: () => void };

/** Бүх хуудсанд нийтлэг толгой, хөл. home биш хуудсанд лого нь нүүр рүү буцаана. */
export function Frame({ lang, theme, setLang, setTheme, nav, children, top, home = false, onSaved }: Props) {
  const w = useMemo(() => words(lang), [lang]);
  const { t } = w;
  const { list } = useSaved();
  const dark = theme === "dark";
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  useEffect(wake, []);
  const logo = (
    <>
      <img src="/logo.svg" alt="" width={46} height={46} />
      <span><b>{t("Тах", "Takh")}</b><small>{t("Авто машины үнэ таамаглах систем", "Mongolia Car Price Estimator")}</small></span>
    </>
  );
  const saved = <><Mark on={list.length > 0} />{list.length > 0 && <span className="count">{list.length}</span>}</>;
  const savedName = `${t("Хадгалсан машинууд", "Saved cars")}: ${list.length}`;
  return (
    <WordsProvider value={w}>
      <div className="app" data-theme={theme}>
        <main className="page">
          <header className="top" ref={top}>
            {home ? <h1 className="brand">{logo}</h1> : <a className="brand" href={withLook("/", lang, theme)}>{logo}</a>}
            <div className="prefs">
              {onSaved ? <button className="btn" onClick={onSaved} aria-label={savedName}>{saved}</button>
                : <a className="btn" href={withLook("/", lang, theme, new URLSearchParams({ tab: "saved" }))} aria-label={savedName}>{saved}</a>}
              <button className="btn" onClick={() => setLang(t("en", "mn"))} aria-label={t("Switch to English", "Монгол хэл рүү шилжих")}>{t("EN", "МН")}</button>
              <button className="btn" onClick={() => setTheme(dark ? "light" : "dark")} aria-label={dark ? t("Өдрийн горим", "Day mode") : t("Шөнийн горим", "Night mode")}>{dark ? <Sun /> : <Moon />}</button>
            </div>
          </header>
          <div className="pattern" aria-hidden="true" />
          {nav}
          {children}
          <div className="pattern" aria-hidden="true" />
          <footer className="foot">
            <a href={withLook("/cars", lang, theme)}>{t("Бүх машины үнэ", "Prices for every car")}</a>
            <p>{t("Үнэ нь 2026 оны 11, 12-р сарын зарын үнэд суурилсан таамаглал бөгөөд албан ёсны үнэлгээ, санхүүгийн зөвлөгөө биш. Энэ төсөл unegui.mn-тэй албан ёсны холбоогүй.",
              "Prices are estimates based on ads from November and December 2026, not an official valuation or financial advice. This project is not affiliated with unegui.mn.")}</p>
          </footer>
        </main>
      </div>
    </WordsProvider>
  );
}
