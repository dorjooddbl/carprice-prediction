"use client";
import { useCallback, useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { carQuery, type Start } from "@/lib/cars";
import { words, WordsProvider } from "@/lib/i18n";
import type { Car, Lang, Theme } from "@/lib/types";
import { About, Deals, Duel } from "./other-tabs";
import { Choose, Details, Result, type Begin } from "./price-tab";

const Sun = () => <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.5" /><path d="M12 2v2.5M12 19.500V22M2 12h2.500M19.5 12H22M4.9 4.900l1.8 1.800M17.3 17.300l1.8 1.800M4.9 19.100l1.8-1.800M17.3 6.700l1.8-1.8" /></svg>;
const Moon = () => <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" aria-hidden="true"><path d="M20 14.500A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.500Z" /></svg>;

export function App({ start }: { start: Start }) {
  const [lang, setLang] = useState<Lang>(start.lang);
  const [theme, setTheme] = useState<Theme>(start.theme);
  const [tab, setTab] = useState(0);
  const [step, setStep] = useState(start.car ? 2 : 0); // хуваалцсан холбоос шууд үр дүнг нээнэ
  const [car, setCar] = useState<Car | null>(start.car);
  const [ask, setAsk] = useState<number | null>(start.ask);
  const [round, setRound] = useState(0); // шинэ машин сонгох бүрд нэмэгдэж, талбаруудыг шинээр эхлүүлнэ
  const [fromAd, setFromAd] = useState(false);
  const w = useMemo(() => words(lang), [lang]);
  const { t } = w;
  const top = useRef<HTMLDivElement>(null);

  const go = useCallback((next: number) => {
    window.history.pushState({ step: next }, "");
    setStep(next);
    top.current?.scrollIntoView();
  }, []);
  const begin = useCallback<Begin>((next, price = null, ad = false) => {
    setCar(next);
    setAsk(price);
    setFromAd(ad);
    setRound((n) => n + 1);
    go(1);
  }, [go]);

  // Утасны «буцах» товч өмнөх алхам руу буцаана
  useEffect(() => {
    const back = (e: PopStateEvent) => setStep(e.state?.step ?? 0);
    window.addEventListener("popstate", back);
    return () => window.removeEventListener("popstate", back);
  }, []);

  // Хаягийн мөр үргэлж одоогийн үр дүнг заана: refresh хийсэн ч алдагдахгүй. Хөтөч хэт олон өөрчлөлтийг хориглодог тул түр хүлээнэ.
  useEffect(() => {
    const save = setTimeout(() => {
      const q = step === 2 && car ? carQuery(car, ask) : new URLSearchParams();
      if (lang === "en") q.set("lang", "en");
      if (theme === "light") q.set("theme", "light");
      window.history.replaceState({ step }, "", q.size ? `/?${q}` : "/");
    }, 300);
    return () => clearTimeout(save);
  }, [step, car, ask, lang, theme]);
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);

  const tabs = [t("Үнэ мэдэх", "Get a price"), t("Харьцуулах", "Compare"), t("Хямд зар", "Good deals"), t("Тухай", "About")];
  const arrows = (e: KeyboardEvent<HTMLDivElement>) => {
    const by = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!by) return;
    const next = (tab + by + tabs.length) % tabs.length;
    setTab(next);
    (e.currentTarget.children[next] as HTMLElement).focus();
  };
  const shown = car ? step : 0;
  const views = [
    <div className="view" key={`${shown}-${round}`}>
      {shown === 0 || !car ? <Choose begin={begin} />
        : shown === 1 ? <Details {...{ car, ask, setCar, setAsk, go, fromAd }} />
        : <Result {...{ car, ask, setCar, setAsk, go, theme }} active={tab === 0} />}
    </div>,
    <Duel key={round} mine={car} active={tab === 1} />, <Deals key="deals" />, <About key="about" />,
  ];
  const dark = theme === "dark";
  return (
    <WordsProvider value={w}>
      <div className="app" data-theme={theme}>
        <main className="page">
          <header className="top" ref={top}>
            <h1 className="brand">
              <img src="/logo.svg" alt="" width={46} height={46} />
              <span><b>{t("Тах", "Takh")}</b><small>{t("Авто машины үнэ таамаглах систем", "Mongolia Car Price Estimator")}</small></span>
            </h1>
            <div className="prefs">
              <button className="btn" onClick={() => setLang(t("en", "mn"))} aria-label={t("Switch to English", "Монгол хэл рүү шилжих")}>{t("EN", "МН")}</button>
              <button className="btn" onClick={() => setTheme(dark ? "light" : "dark")} aria-label={dark ? t("Өдрийн горим", "Day mode") : t("Шөнийн горим", "Night mode")}>{dark ? <Sun /> : <Moon />}</button>
            </div>
          </header>
          <div className="pattern" aria-hidden="true" />
          <div className="tabs" role="tablist" onKeyDown={arrows}>
            {tabs.map((name, i) => <button key={i} id={`tab${i}`} role="tab" aria-selected={tab === i} aria-controls={`view${i}`} tabIndex={tab === i ? 0 : -1} onClick={() => setTab(i)}>{name}</button>)}
          </div>
          {views.map((v, i) => <div className="view" key={i} id={`view${i}`} role="tabpanel" aria-labelledby={`tab${i}`} hidden={tab !== i}>{v}</div>)}
          <div className="pattern" aria-hidden="true" />
          <footer className="foot">{t("Үнэ нь 2026 оны 11, 12-р сарын зарын үнэд суурилсан таамаглал бөгөөд албан ёсны үнэлгээ, санхүүгийн зөвлөгөө биш. Энэ төсөл unegui.mn-тэй албан ёсны холбоогүй.",
            "Prices are estimates based on ads from November and December 2026, not an official valuation or financial advice. This project is not affiliated with unegui.mn.")}</footer>
        </main>
      </div>
    </WordsProvider>
  );
}
