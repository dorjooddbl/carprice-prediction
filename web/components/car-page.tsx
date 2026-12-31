"use client";
import { useEffect, useState, type CSSProperties, type ReactNode } from "react";
import { carQuery, newCar, shape, slug, TABS, withLook } from "@/lib/cars";
import { useWords } from "@/lib/i18n";
import type { YearRow } from "@/lib/pages";
import type { Ad, Car, CarInfo, Lang, Theme } from "@/lib/types";
import { Fold } from "./inputs";
import { Frame, TabIcon } from "./frame";
import { SaveButton } from "./saved";
import { Ads, Panel, Plate, Sky } from "./scene";
import { YearChart } from "./year-chart";

export type CarPageData = { info: CarInfo; years: YearRow[]; dots: [number, number][]; ads: Ad[]; others: CarInfo[] };
type Look = { lang: Lang; theme: Theme };

/** Нүүрнээс гадуурх хуудас: хэл, горимоо хаягтаа хадгална, табууд нь нүүр рүү холбоостой */
function Outside({ start, path, children }: { start: Look; path: string; children: (look: Look) => ReactNode }) {
  const [lang, setLang] = useState(start.lang);
  const [theme, setTheme] = useState(start.theme);
  useEffect(() => { window.history.replaceState(null, "", withLook(path, lang, theme)); }, [path, lang, theme]);
  return <Frame {...{ lang, theme, setLang, setTheme }} nav={<Links lang={lang} theme={theme} />}>{children({ lang, theme })}</Frame>;
}

function Links({ lang, theme }: Look) {
  const { t } = useWords();
  const names = [t("Үнэ мэдэх", "Get a price"), t("Харьцуулах", "Compare"), t("Хямд зар", "Good deals"), t("Тухай", "About")];
  return (
    <nav className="tabs" aria-label={t("Үндсэн цэс", "Main menu")}>
      {names.map((n, i) => <a key={n} href={withLook("/", lang, theme, i ? new URLSearchParams({ tab: TABS[i] }) : undefined)}><TabIcon i={i} />{n}</a>)}
    </nav>
  );
}

export function CarPage({ start, ...data }: CarPageData & { start: Look }) {
  return <Outside start={start} path={`/${slug(data.info)}`}>{(look) => <Overview {...data} look={look} />}</Outside>;
}

function Overview({ info, years, dots, ads, others, look }: CarPageData & { look: Look }) {
  const { t, label, km, mil, span } = useWords();
  const car: Car = newCar(info), name = label(info);
  const [, , price, low, high] = years.find((y) => y[0] === car.year)!;
  const open = withLook("/", look.lang, look.theme, carQuery(car, null));
  return (
    <>
      <div className="scene">
        <Sky size="low" />
        <div className="road" aria-hidden="true"><div className={`car ${shape(car)} one`} style={{ "--p": 74 } as CSSProperties} /></div>
      </div>
      <Panel className="price">
        <h1 className="title">{t(`${name} үнэ`, `${name} price in Mongolia`)}</h1>
        <div>
          <div className="what">{t(`Ердийн ${car.year} он, ${km(car.mileage)} явсан, Монголд шинээр орж ирсэн`, `A typical ${car.year} with ${km(car.mileage)}, newly imported to Mongolia`)}</div>
          <Plate price={price} />
          <p>{t(<>Ийм машиныг ихэвчлэн <b>{span({ price, low, high })}</b>-ийн хооронд зарж байна.</>, <>Cars like this are usually listed at <b>{span({ price, low, high })}</b>.</>)}</p>
          {info.n < 3 && <p className="note">{t(`Манайд ийм ${info.n} л зар байгаа тул үнэ нь баримжаа төдий.`, `We only have ${info.n} ${info.n === 1 ? "ad" : "ads"} for this model, so treat the price as a rough guide.`)}</p>}
        </div>
        <div className="share"><a className="btn main" href={open}>{t("Өөрийн машинаа бодуулах", "Price your own car")}</a><SaveButton car={car} ask={null} /></div>
      </Panel>
      <Panel>
        <h2>{t("Он бүрийн үнэ", "Price by year")}</h2>
        <p className="note">{t("Тухайн онд нь тохирсон ердийн гүйлттэй, Монголд шинээр орж ирсэн машинаар тооцов.", "For newly imported cars with the usual mileage for their age.")}</p>
        {years.length > 2 && <YearChart rows={years} ads={dots} />}
        <YearTable rows={years} fold={years.length > 2} />
      </Panel>
      <Panel>
        <h2>{t("Бодит зарууд", "Real ads")}</h2>
        <p className="note">{t(`2026 оны 11, 12-р сарын ${info.n} зараас. Дарвал зар нь нээгдэнэ, зарим нь аль хэдийн зарагдсан байж болно.`, `From ${info.n} ${info.n === 1 ? "ad" : "ads"} posted in November and December 2026. Click one to open it; some may already be sold.`)}</p>
        <Ads ads={ads} />
      </Panel>
      {others.length > 0 && (
        <Panel>
          <h2>{t(`${info.brand}: бусад загвар`, `Other ${info.brand} models`)}</h2>
          <CarLinks cars={others} look={look} />
        </Panel>
      )}
    </>
  );
}

function YearTable({ rows, fold }: { rows: YearRow[]; fold: boolean }) {
  const { t, km, mil, span } = useWords();
  const table = (
    <div className="wide"><table>
      <thead><tr>{[t("Он", "Year"), t("Гүйлт", "Mileage"), t("Үнэ", "Price"), t("Ердийн хүрээ", "Usual range")].map((h) => <th key={h} scope="col">{h}</th>)}</tr></thead>
      <tbody>{[...rows].reverse().map(([y, k, price, low, high]) => <tr key={y}><th scope="row">{y}</th><td>{km(k)}</td><td><b>{mil(price)}</b></td><td>{span({ price, low, high })}</td></tr>)}</tbody>
    </table></div>
  );
  return fold ? <Fold title={t("Хүснэгтээр харах", "Show as a table")}>{table}</Fold> : table;
}

function CarLinks({ cars, look }: { cars: CarInfo[]; look: Look }) {
  const { label } = useWords();
  return <div className="chips">{cars.map((c) => <a className="btn" key={slug(c)} href={withLook(`/${slug(c)}`, look.lang, look.theme)}>{label(c)}</a>)}</div>;
}

export function AllCars({ start, brands }: { start: Look; brands: [brand: string, cars: CarInfo[]][] }) {
  return <Outside start={start} path="/cars">{(look) => <Brands brands={brands} look={look} />}</Outside>;
}
function Brands({ brands, look }: { brands: [string, CarInfo[]][]; look: Look }) {
  const { t } = useWords();
  return (
    <>
      <h1 className="title">{t("Бүх машины үнэ", "Prices for every car")}</h1>
      <p className="note">{t("Загвараа сонгоод он бүрийн үнэ, бодит заруудыг нь хараарай.", "Pick a model to see its price by year and real ads.")}</p>
      {brands.map(([brand, cars]) => <Panel key={brand}><h2>{brand}</h2><CarLinks cars={cars} look={look} /></Panel>)}
    </>
  );
}
