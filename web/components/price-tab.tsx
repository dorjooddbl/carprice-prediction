"use client";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError, post, useApi } from "@/lib/api";
import { carQuery, feature, findCar, hasPage, newCar, POPULAR, slug, withLook } from "@/lib/cars";
import { useWords } from "@/lib/i18n";
import type { Car, PriceResult, Theme } from "@/lib/types";
import { AskPrice, SpecsForm, Usage } from "./car-form";
import { Curve } from "./curve";
import { CarSearch, Fold } from "./inputs";
import { SaveButton } from "./saved";
import { EditSheet } from "./sheet";
import { Ads, Panel, PriceCard, PriceRoad, Reasons, Steps, VerdictCard, Welcome } from "./scene";

export type Begin = (car: Car, ask?: number | null, fromAd?: boolean) => void;

/** API хариу өгөхгүй эсвэл удаж байх үед */
export function Waiting({ failed, slow, retry }: { failed: boolean; slow: boolean; retry: () => void }) {
  const { t } = useWords();
  return (
    <Panel className="waiting">
      <p role="status">
        {failed ? t("Үнийг тооцож чадсангүй. Интернэт холболтоо шалгаад дахин оролдоорой.", "We could not work out the price. Check your connection and try again.")
          : slow ? t("Тооцоолуур сэрж байна. 1–2 минут болж магадгүй, хуудсаа нээлттэй үлдээгээрэй…", "The calculator is waking up. This can take a minute or two, please keep this page open…") : t("Үнийг тооцож байна…", "Working out the price…")}
      </p>
      {failed && <button className="btn" onClick={retry}>{t("Дахин оролдох", "Try again")}</button>}
    </Panel>
  );
}

export function Choose({ begin }: { begin: Begin }) {
  const { t, label } = useWords();
  const [url, setUrl] = useState("");
  const [text, setText] = useState("");
  const [state, setState] = useState<"" | "busy" | "unknown" | "failed">("");
  const send = async (e: FormEvent) => {
    e.preventDefault();
    setState("busy");
    try {
      const { car, ask } = await post<{ car: Partial<Car>; ask: number | null }>("parse", { url, text });
      const info = findCar(car.brand, car.model);
      if (!info) return setState("unknown");
      setState("");
      begin(newCar(info, car), ask, true);
    } catch (err) {
      setState(err instanceof ApiError && err.status === 422 ? "unknown" : "failed");
    }
  };
  return (
    <>
      <Welcome />
      <Panel>
        <Steps now={0} />
        <h2>{t("Ямар машин бэ?", "Which car is it?")}</h2>
        <CarSearch hideLabel label={t("Машинаа хайх", "Search for a car")} onPick={(c) => begin(newCar(c))} />
        <p className="note">{t("Эсвэл түгээмэл машинаас сонгоорой:", "Or pick a popular one:")}</p>
        <div className="chips">{POPULAR.map((c) => <button className="btn" key={label(c)} onClick={() => begin(newCar(c))}>{label(c)}</button>)}</div>
      </Panel>
      <Panel>
        <h3>{t("Unegui дээр зар харж байна уу?", "Looking at an ad on Unegui?")}</h3>
        <p className="note">{t("Зарын холбоосыг хуулж тавибал машиныг нь бид бөглөнө.", "Paste the link and we will fill in the car for you.")}</p>
        <form className="link-form" onSubmit={send}>
          <input className="box" type="text" inputMode="url" value={url} onChange={(e) => setUrl(e.target.value)} aria-label={t("Зарын холбоос", "Ad link")} placeholder="https://www.unegui.mn/adv/..." />
          <button className="btn main" disabled={state === "busy"}>{state === "busy" ? t("Шалгаж байна…", "Checking…") : t("Зарыг шалгах", "Check this ad")}</button>
          {(state === "unknown" || state === "failed") && (
            <p className="alert" role="alert">
              {state === "unknown" ? t("Энэ холбоосоос машиныг таньсангүй. Дээрх хайлтаас машинаа сонгоорой.", "We could not recognise a car in this link. Please search for it above.")
                : t("Холбогдож чадсангүй. Дахин оролдоорой.", "Could not connect. Please try again.")}
            </p>
          )}
          <Fold title={t("Зарын мэдээллийг мөн хуулж тавих (илүү нарийн)", "Paste the ad details too (more accurate)")}>
            <textarea className="box" rows={4} value={text} onChange={(e) => setText(e.target.value)} aria-label={t("Зарын мэдээлэл", "Ad details")}
              placeholder={t("Зарын хуудаснаас «Явсан: 120000 км, Мотор багтаамж: 1.8 л, …» хэсгийг хуулна", "Copy the specification lines from the ad page")} />
          </Fold>
        </form>
      </Panel>
    </>
  );
}

type Edit = { car: Car; ask: number | null; setCar: (c: Car) => void; setAsk: (v: number | null) => void; go: (step: number) => void };

export function Details({ car, ask, setCar, setAsk, go, fromAd }: Edit & { fromAd: boolean }) {
  const { t, label } = useWords();
  return (
    <Panel>
      <Steps now={1} />
      <h2>{label(car)}</h2>
      {fromAd && <p className="note">{t("Зараас бөглөлөө. Зөв эсэхийг хараад үргэлжлүүлээрэй.", "Filled in from the ad. Check it and continue.")}</p>}
      <Usage car={car} onChange={setCar} />
      <AskPrice ask={ask} onChange={setAsk} />
      <div className="nav">
        <button className="btn" onClick={() => go(0)}>{t("Буцах", "Back")}</button>
        <button className="btn main" onClick={() => go(2)}>{t("Үнийг харах", "Show the price")}</button>
      </div>
    </Panel>
  );
}

/** Утсан дээр системийн хуваалцах цэс, компьютерт холбоос хуулна. */
function Share({ car, ask, theme, price }: { car: Car; ask: number | null; theme: Theme; price: number }) {
  const { t, lang, title, mil } = useWords();
  const [said, setSaid] = useState<"" | "done" | "manual">("");
  const [link, setLink] = useState("");
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(timer.current), []);
  const share = async () => {
    const url = location.origin + withLook("/", lang, theme, carQuery(car, ask)), text = `${title(car)}: ${mil(price)}`;
    if (navigator.share && matchMedia("(pointer: coarse)").matches) {
      try { return await navigator.share({ title: text, text, url }); } catch (e) { if ((e as Error).name === "AbortError") return; }
    }
    try {
      await navigator.clipboard.writeText(url);
      setSaid("done");
      clearTimeout(timer.current);
      timer.current = setTimeout(() => setSaid(""), 4000);
    } catch { setLink(url); setSaid("manual"); }
  };
  return (
    <div className="share">
      <SaveButton car={car} ask={ask} />
      <button className="btn" onClick={share}>{t("Үр дүнг хуваалцах", "Share this result")}</button>
      <span className="note" role="status">{said === "done" ? t("Холбоос хуулагдлаа", "Link copied") : said === "manual" ? t("Доорх холбоосыг хуулаарай", "Copy the link below") : ""}</span>
      {said === "manual" && <input className="box" readOnly value={link} aria-label={t("Холбоос", "Link")} onFocus={(e) => e.target.select()} />}
    </div>
  );
}

export function Result({ car, ask, setCar, setAsk, go, theme, active }: Edit & { theme: Theme; active: boolean }) {
  const w = useWords();
  const { t, mil } = w;
  const api = useApi<PriceResult, { car: Car }>("price", active ? { car } : null);
  const r = api.data, shown = api.for?.car ?? car; // үнэ, гарчиг хоёр үргэлж нэг машиных байна
  return (
    <>
      <div className="result">
        <div>
          {!r || api.failed ? <Waiting {...api} /> : (
            <>
              <Panel className={api.busy ? "busy" : ""}><PriceCard car={shown} r={r} /></Panel>
              <PriceRoad car={shown} r={r} ask={ask} />
              {ask !== null && <VerdictCard ask={ask} r={r} />}
              <Share car={shown} ask={ask} theme={theme} price={r.price} />
              <Panel>
                <h3>{t("Энэ үнэ яаж гарсан бэ?", "How did we get this price?")}</h3>
                <p className="note">{t(`Манай өгөгдлийн жишиг машин ${mil(r.base)}. Таны машиныг түүнээс юу үнэтэй (ногоон), юу хямд (улбар шар) болгосон бэ:`,
                  `The baseline car in our data is ${mil(r.base)}. This is what makes yours worth more (green) or less (orange):`)}</p>
                <Reasons rows={r.parts.map(([n, amount]) => { const [name, detail] = feature(n, shown, w); return { name, detail, amount }; })} />
              </Panel>
            </>
          )}
        </div>
        <EditSheet car={shown} r={api.failed ? null : r} ask={ask} busy={api.busy}>
          <Usage car={car} onChange={setCar} />
          <AskPrice ask={ask} onChange={setAsk} />
          <Fold title={t("Нарийн үзүүлэлт", "More details")}><SpecsForm car={car} onChange={setCar} /></Fold>
          <button className="btn" onClick={() => go(0)}>{t("Өөр машин үзэх", "Check another car")}</button>
        </EditSheet>
      </div>
      {r && !api.failed && (
        <>
          <Panel>
            <h3>{t("Төстэй машин хэдээр зарагдаж байна вэ?", "What do similar cars sell for?")}</h3>
            {r.similar.length ? (
              <>
                <p className="note">{t("2026 оны 11, 12-р сарын бодит зарууд. Дарвал зар нь нээгдэнэ, зарим нь аль хэдийн зарагдсан байж болно.",
                  "Real ads from November and December 2026. Click one to open it; some may already be sold.")}</p>
                <Ads ads={r.similar} />
              </>
            ) : <p className="note">{t("Төстэй зар олдсонгүй.", "No similar ads found.")}</p>}
            {hasPage(shown) && <a className="more" href={withLook(`/${slug(shown)}`, w.lang, theme)}>{t(`${w.label(shown)}: он бүрийн үнэ, бүх мэдээлэл`, `${w.label(shown)}: price by year and more`)}</a>}
          </Panel>
          <Fold title={t("Гүйлт нэмэгдвэл үнэ нь хэр буурах вэ?", "How much does mileage lower the price?")}><Curve points={r.curve} now={shown.mileage} /></Fold>
        </>
      )}
    </>
  );
}
