"use client";
import { useCallback, useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { carQuery, TABS, withLook, type Start } from "@/lib/cars";
import { words } from "@/lib/i18n";
import { Frame, TabIcon } from "./frame";
import type { Car, Lang, Theme } from "@/lib/types";
import { About, Deals, Duel } from "./other-tabs";
import { Choose, Details, Result, type Begin } from "./price-tab";
import { SavedCars } from "./saved";

const SAVED = TABS.indexOf("saved");

export function App({ start }: { start: Start }) {
  const [lang, setLang] = useState<Lang>(start.lang);
  const [theme, setTheme] = useState<Theme>(start.theme);
  const [tab, setTab] = useState(start.tab);
  const [step, setStep] = useState(start.car ? 2 : 0); // хуваалцсан холбоос шууд үр дүнг нээнэ
  const [car, setCar] = useState<Car | null>(start.car);
  const [ask, setAsk] = useState<number | null>(start.ask);
  const [round, setRound] = useState(0); // шинэ машин сонгох бүрд нэмэгдэж, талбаруудыг шинээр эхлүүлнэ
  const [fromAd, setFromAd] = useState(false);
  const [pair, setPair] = useState<[Car, Car] | null>(null); // хадгалснаас сонгосон хоёр
  const [moved, setMoved] = useState(0); // «буцах» дарахад хаягийн мөрийг дахин тааруулна
  const { t } = useMemo(() => words(lang), [lang]);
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
    setPair(null);
    setRound((n) => n + 1);
    go(1);
  }, [go]);

  // Утасны «буцах» товч өмнөх алхам руу буцаана
  useEffect(() => {
    const back = (e: PopStateEvent) => { setStep(e.state?.step ?? 0); setMoved((n) => n + 1); };
    window.addEventListener("popstate", back);
    return () => window.removeEventListener("popstate", back);
  }, []);

  // Хаягийн мөр үргэлж одоогийн үр дүнг заана: refresh хийсэн ч алдагдахгүй. Хөтөч хэт олон өөрчлөлтийг хориглодог тул түр хүлээнэ.
  useEffect(() => {
    const save = setTimeout(() => {
      const q = step === 2 && car ? carQuery(car, ask) : new URLSearchParams();
      if (tab) q.set("tab", TABS[tab]);
      window.history.replaceState({ step }, "", withLook("/", lang, theme, q));
    }, 300);
    return () => clearTimeout(save);
  }, [step, car, ask, lang, theme, tab, moved]);

  const tabs = [t("Үнэ мэдэх", "Get a price"), t("Харьцуулах", "Compare"), t("Хямд зар", "Good deals"), t("Тухай", "About")];
  const arrows = (e: KeyboardEvent<HTMLDivElement>) => {
    const by = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!by) return;
    const next = ((tab === SAVED ? 0 : tab) + by + tabs.length) % tabs.length;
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
    <Duel key={round} mine={car} pair={pair} active={tab === 1} />, <Deals key="deals" />, <About key="about" />,
  ];
  const nav = (
    <div className="tabs" role="tablist" onKeyDown={arrows}>
      {tabs.map((name, i) => <button key={i} id={`tab${i}`} role="tab" aria-selected={tab === i} aria-controls={`view${i}`} tabIndex={tab === i || (tab === SAVED && !i) ? 0 : -1} onClick={() => { setTab(i); window.scrollTo(0, 0); }}><TabIcon i={i} />{name}</button>)}
    </div>
  );
  return (
    <Frame home {...{ lang, setLang, theme, setTheme, top, nav }} onSaved={() => setTab(SAVED)}>
      {views.map((v, i) => <div className="view" key={i} id={`view${i}`} role="tabpanel" aria-labelledby={`tab${i}`} hidden={tab !== i}>{v}</div>)}
      <div className="view" hidden={tab !== SAVED}>
        <SavedCars active={tab === SAVED} start={() => setTab(0)}
          open={(c, price) => { setCar(c); setAsk(price); setFromAd(false); setPair(null); setRound((n) => n + 1); setTab(0); go(2); }}
          compare={(a, b) => { setPair([a, b]); setRound((n) => n + 1); setTab(1); top.current?.scrollIntoView(); }} />
      </div>
    </Frame>
  );
}
