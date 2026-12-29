"use client";
import type { CSSProperties, ReactNode } from "react";
import { judge, shape, type Verdict } from "@/lib/cars";
import { int, useWords } from "@/lib/i18n";
import type { Ad, Car, PriceResult, Range } from "@/lib/types";

const vars = (v: Record<string, number | string>) => Object.fromEntries(Object.entries(v).map(([k, x]) => [`--${k}`, x])) as CSSProperties;

export function Sky({ size = "" }: { size?: string }) {
  return (
    <div className={`sky ${size}`} aria-hidden="true">
      {["stars", "sun", "moon", "cloud", "cloud b", "hills", "ger", "smoke", "smoke b"].map((c) => <i key={c} className={c} />)}
    </div>
  );
}

export function Welcome() {
  const { t } = useWords();
  return (
    <div className="scene">
      <Sky size="tall" />
      <div className="road" aria-hidden="true"><div className="car family one" style={vars({ p: 72 })} /></div>
      <div className="pitch">
        <b>{t("Энэ машин хэдэн төгрөгийн үнэтэй вэ?", "What is this car really worth?")}</b>
        <span>{t("Хоёр асуултад хариулаад зах зээлийн үнийг нь мэдээрэй.", "Answer two questions and get its market price in Mongolia.")}</span>
      </div>
    </div>
  );
}

export function Steps({ now }: { now: 0 | 1 }) {
  const { t } = useWords();
  const at = [4, 66];
  const name = [t("Машинаа сонгох", "Choose the car"), t("Он, гүйлт", "Year and mileage")][now];
  return (
    <div className="steps">
      <div className="lane" aria-hidden="true"><i className="family one" style={vars({ p: at[now], from: at[0] })} /></div>
      <span>{t(`${now + 1}-р алхам`, `Step ${now + 1} of 2`)}: {name}</span>
    </div>
  );
}

/** Машин замын аль хэсэгт зогссоноор үнэ хямд, үнэтэйг харуулна. Зах зээлийн хүрээ үргэлж замын 27–73%-д байна. */
export function PriceRoad({ car, r, ask }: { car: Car; r: Range; ask: number | null }) {
  const { t, mil, span } = useWords();
  const v = ask ?? r.price;
  const p = Math.max(9, Math.min(91, 27 + ((v - r.low) / (r.high - r.low)) * 46)).toFixed(1);
  return (
    <div className="scene">
      <Sky />
      <div className="road">
        <div className={`car ${shape(car)} one`} style={vars({ p })} />
        <div className="say" style={vars({ p })}>{ask ? t("Зарын үнэ", "Asking price") : t("Таны машин", "Your car")} {mil(v)}</div>
      </div>
      <div className="zones">
        <div className="good">{t("Хямд", "Cheap")}<span>{t(`${mil(r.low)}-с доош`, `below ${mil(r.low)}`)}</span></div>
        <div className="fair">{t("Зах зээлийн үнэ", "Market price")}<span>{span(r)}</span></div>
        <div className="bad">{t("Үнэтэй", "Expensive")}<span>{t(`${mil(r.high)}-с дээш`, `above ${mil(r.high)}`)}</span></div>
      </div>
    </div>
  );
}

/** Үнэ, машины улсын дугаар шиг */
export function Plate({ price }: { price: number }) {
  const { t, mil } = useWords();
  const tenths = Math.round(price / 1e5);
  return (
    <div className="plate" role="img" aria-label={mil(price)}>
      <i />
      <div className="num"><span className="n" style={vars({ to: Math.floor(tenths / 10) })} />.{tenths % 10}<small>{t("сая ₮", "million ₮")}</small></div>
    </div>
  );
}

export function PriceCard({ car, r }: { car: Car; r: PriceResult }) {
  const { t, title, km, span } = useWords();
  const { n, level, median_ape } = r.reliability;
  const [kind, dots, trust] = {
    "Өндөр": ["", 3, t("Найдвартай таамаглал", "Reliable estimate")] as const,
    "Дунд": ["mid", 2, t("Дунд зэргийн найдвартай", "Fairly reliable")] as const,
    "Бага": ["low", 1, t("Найдвар багатай, зөвхөн баримжаа болгоорой", "Low reliability, treat as a rough guide")] as const,
  }[level];
  const basis = n
    ? t(`ижил загварын ${n} зартай харьцуулсан, ердийн алдаа ${int(median_ape)}% орчим`,
        `compared with ${n} ${n === 1 ? "ad" : "ads"} for this model, typical error about ${int(median_ape)}%`)
    : t("ижил загварын зар олдоогүй", "no ads found for this model");
  return (
    <div className="price">
      <div className="what">{title(car)}, {km(car.mileage)}</div>
      <Plate price={r.price} />
      <p>{t(<>Ийм машиныг ихэвчлэн <b>{span(r)}</b>-ийн хооронд зарж байна.</>, <>Cars like this are usually listed at <b>{span(r)}</b>.</>)}</p>
      <div className={`trust ${kind}`}>
        <em aria-hidden="true">{[0, 1, 2].map((i) => <i key={i} className={i < dots ? "on" : ""} />)}</em>
        <span>{trust}: {basis}.</span>
      </div>
    </div>
  );
}

/** Логоны салаа зам: зүүн = авах, баруун = болгоомжлох. Дүгнэлтэд тохирох салаа нь асна. */
export function VerdictCard({ ask, r }: { ask: number; r: Range }) {
  const { t, mil } = useWords();
  const kind = judge(ask, r);
  const diff = ask - r.price;
  const word = { good: t("Хямд байна", "Good price"), fair: t("Боломжийн", "Fair price"), bad: t("Үнэтэй байна", "Overpriced") }[kind];
  const body = Math.abs(diff) / r.price < 0.02
    ? t("Бидний тооцсон үнэтэй бараг ижил.", "Almost exactly our estimate.")
    : t(`Бидний тооцсон үнээс ${mil(Math.abs(diff))}-өөр ${diff > 0 ? "өндөр" : "бага"}.`, `${mil(Math.abs(diff))} ${diff > 0 ? "above" : "below"} our estimate.`);
  const tip = {
    good: t("Яагаад хямд байгааг асууж, машиныг биечлэн сайн үзээрэй.", "Ask why it is cheap and inspect the car in person."),
    fair: t("Зах зээлийн ердийн хүрээнд багтаж байна.", "It is within the usual market range."),
    bad: t("Үнэ тохирч үзэх эсвэл доорх төстэй заруудтай харьцуулаарай.", "Try negotiating, or compare it with the similar ads below."),
  }[kind];
  const roads: [string, Verdict][] = [["M30 68V34L12 8", "good"], ["M30 68V34L48 8", "bad"]];
  const lit = (side: Verdict) => kind === "fair" || kind === side;
  roads.sort((a, b) => Number(lit(a[1])) - Number(lit(b[1])));
  return (
    <div className={`verdict ${kind}`} key={kind}>
      <svg className="fork" viewBox="0 0 60 70" aria-hidden="true">{roads.map(([d, side]) => <path key={side} d={d} className={lit(side) ? "on" : "off"} />)}</svg>
      <b className="stamp">{word}</b>
      <span>{body} {tip}</span>
    </div>
  );
}

export function Reasons({ rows }: { rows: { name: string; detail: string; amount: number }[] }) {
  const { t } = useWords();
  const top = Math.max(1, ...rows.map((r) => Math.abs(r.amount)));
  return (
    <div className="why">
      {rows.map(({ name, detail, amount }) => {
        const m = Math.abs(amount) / 1e6;
        const text = m.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
        return (
          <div className="row" key={name}>
            <div>{name}{detail && <span>{detail}</span>}</div>
            <div className={`bar ${amount >= 0 ? "up" : "down"}`}><i style={vars({ w: Math.max((Math.abs(amount) / top) * 100, 2).toFixed(0) })} /></div>
            <div className="val">{amount >= 0 ? "+" : "−"}{t(`${text} сая`, `₮${text}M`)}</div>
          </div>
        );
      })}
    </div>
  );
}

/** Зарын картууд. Карт бүхэлдээ unegui.mn рүү холбоостой. */
export function Ads({ ads }: { ads: Ad[] }) {
  const { t, mil, val, km } = useWords();
  return (
    <div className="ads">
      {ads.map((x) => {
        const kind = judge(x.price, x);
        const gap = int(Math.abs((x.price - x.pred) / x.pred) * 100);
        const tag = {
          good: t(`Тооцсон үнээс ${gap}% хямд`, `${gap}% below estimate`), bad: t(`Тооцсон үнээс ${gap}% үнэтэй`, `${gap}% above estimate`),
          fair: t("Зах зээлийн үнэд", "Market price"),
        }[kind];
        return (
          <a key={x.url} href={x.url} target="_blank" rel="noopener">
            <b>{mil(x.price)}</b>
            <div className="name">{x.brand} {val(x.model)}</div>
            <div className="m">{x.year}{t(" он", "")}, {x.mileage === null ? t("гүйлт тодорхойгүй", "mileage unknown") : km(x.mileage)}</div>
            <div className={`tag ${kind}`}>{tag}</div>
          </a>
        );
      })}
    </div>
  );
}

/** Хоёр машин үнийнхээ хэмжээгээр урагшилна. */
export function Race({ cars }: { cars: { car: Car; price: number }[] }) {
  const { title, mil } = useWords();
  const top = Math.max(...cars.map((c) => c.price));
  return (
    <div className="scene">
      <Sky size="low" />
      {cars.map(({ car, price }, i) => (
        <div className="road lap" key={i}>
          <div className={`car ${shape(car)} ${i ? "two" : "one"}`} style={vars({ p: (14 + (price / top) * 74).toFixed(1) })} />
          <div className="say">{title(car)}: {mil(price)}</div>
        </div>
      ))}
    </div>
  );
}

export function Stats({ items }: { items: [value: string, text: string][] }) {
  return <div className="stats">{items.map(([v, x]) => <div key={x}><b>{v}</b><span>{x}</span></div>)}</div>;
}

export const Panel = ({ children, className = "" }: { children: ReactNode; className?: string }) => <section className={`panel ${className}`}>{children}</section>;
