"use client";
import { useState } from "react";
import { useApi } from "@/lib/api";
import { CARS, feature, meta, newCar, POPULAR, sameModel } from "@/lib/cars";
import { int, useWords } from "@/lib/i18n";
import type { Car, CompareResult, Level } from "@/lib/types";
import { Usage } from "./car-form";
import { CarSearch, Fold, Slider } from "./inputs";
import { Waiting } from "./price-tab";
import { Ads, Panel, Race, Reasons, Stats } from "./scene";

export function Duel({ mine, pair, active }: { mine: Car | null; pair: [Car, Car] | null; active: boolean }) {
  const w = useWords();
  const { t, label, mil } = w;
  // Хэрэглэгч энд өөрчлөх хүртэл эхний машин нь «Үнэ мэдэх» дээрхийг дагана
  const [left, setLeft] = useState(pair?.[0] ?? null);
  const [right, setRight] = useState(pair?.[1] ?? null);
  const a = left ?? mine ?? newCar(POPULAR[1]);
  const b = right ?? newCar(POPULAR.slice(1).find((c) => !sameModel(c, mine ?? POPULAR[1]))!);
  const api = useApi<CompareResult, { a: Car; b: Car }>("compare", active ? { a, b } : null);
  const r = api.data, A = api.for?.a ?? a, B = api.for?.b ?? b;
  const gap = r ? r.prices[1].price - r.prices[0].price : 0;
  const [hi, lo] = gap > 0 ? [B, A] : [A, B];
  const rows = (r?.parts ?? []).filter(([, v]) => Math.abs(v) >= 5e4).map(([n, amount]) => {
    const [name, d1] = feature(n, hi, w), d2 = feature(n, lo, w)[1];
    return { name, detail: d1 === d2 ? "" : `${d1} / ${d2}`, amount };
  });
  const nth = gap > 0 ? 2 : 1;
  const who = sameModel(A, B) ? t(`${nth}-р машин`, `Car ${nth}`) : label(hi);
  return (
    <>
      <h2>{t("Хоёр машины аль нь үнэтэй вэ?", "Which of two cars is worth more?")}</h2>
      <div className="two">
        {([[a, setLeft], [b, setRight]] as const).map(([car, set], i) => (
          <Panel key={i}>
            <CarSearch label={t(`${i + 1}-р машин`, `Car ${i + 1}`)} value={car} onPick={(c) => set(newCar(c))} />
            <Usage key={label(car)} car={car} onChange={set} />
          </Panel>
        ))}
      </div>
      {!r || api.failed ? <Waiting {...api} /> : (
        <>
          <Race cars={[{ car: A, price: r.prices[0].price }, { car: B, price: r.prices[1].price }]} />
          <Panel className={api.busy ? "busy" : ""}>
            {Math.abs(gap) < 1e5 ? <h3>{t("Хоёр машин бараг ижил үнэтэй", "Both cars are worth about the same")}</h3> : (
              <>
                <h3>{t(`${who} ${mil(Math.abs(gap))}-өөр үнэтэй`, `${who} is worth ${mil(Math.abs(gap))} more`)}</h3>
                <p className="note">{t("Яагаад гэвэл (ногоон нь зөрүүг нэмсэн, улбар шар нь багасгасан):", "Here is why (green adds to the gap, orange reduces it):")}</p>
                <Reasons rows={rows} />
              </>
            )}
            {r.prices[0].low <= r.prices[1].high && r.prices[1].low <= r.prices[0].high && (
              <p className="note">{t("Энэ хоёрын ердийн үнийн хүрээ давхцдаг тул тодорхой хоёр зар дээр зөрүү өөр байж болно.", "Their usual price ranges overlap, so two specific ads may differ from this.")}</p>
            )}
          </Panel>
        </>
      )}
    </>
  );
}

const BRANDS = [...new Set(CARS.map((c) => c.brand))]
  .map((brand) => ({ brand, n: CARS.reduce((s, c) => s + (c.brand === brand ? c.n : 0), 0) })).sort((a, b) => b.n - a.n).map((x) => x.brand);
const NO_LIMIT = 300;

export function Deals() {
  const { t } = useWords();
  const [budget, setBudget] = useState(NO_LIMIT);
  const [brands, setBrands] = useState<string[]>([]);
  const found = meta.deals.filter((x) => (budget === NO_LIMIT || x.price <= budget * 1e6) && (!brands.length || brands.includes(x.brand)));
  const more = found.length > 12;
  return (
    <>
      <h2>{t("Тооцсон үнээсээ хямд зарууд", "Ads priced below our estimate")}</h2>
      <p className="note">{t("2026 оны 11, 12-р сарын зараас зах зээлийн үнээсээ доогуур байсныг нь түүв. Хэт хямд бол осол, эвдрэлтэй эсвэл зар нь алдаатай байж болзошгүй тул машиныг заавал биечлэн үзээрэй.",
        "Ads from November and December 2026 that were priced below the market. A very low price can mean damage, an accident or a mistake in the ad, so always inspect the car in person.")}</p>
      <Panel>
        <div className="two">
          <Slider label={t("Хэдэн сая төгрөг хүртэл?", "What is your budget?")} value={budget} min={10} max={NO_LIMIT} step={5} onChange={setBudget}
            show={budget === NO_LIMIT ? t("Хязгааргүй", "No limit") : t(`${budget} сая ₮`, `₮${budget}M`)} />
          <div className="field">
            <label className="cap" htmlFor="brand">{t("Ямар марк?", "Which brand?")}</label>
            <select id="brand" className="box" value="" onChange={(e) => setBrands([...brands, e.target.value])}>
              <option value="">{brands.length ? t("Өөр марк нэмэх", "Add another brand") : t("Бүх марк", "All brands")}</option>
              {BRANDS.filter((x) => !brands.includes(x)).map((x) => <option key={x}>{x}</option>)}
            </select>
          </div>
        </div>
        {brands.length > 0 && (
          <div className="chips">{brands.map((x) => <button className="btn" key={x} aria-label={t(`${x} хасах`, `Remove ${x}`)} onClick={() => setBrands(brands.filter((y) => y !== x))}>{x} ✕</button>)}</div>
        )}
      </Panel>
      {found.length ? (
        <>
          <p className="note" role="status">{t(`${found.length} зар олдлоо${more ? ", хамгийн хямд 12-ыг харуулав." : "."}`, `${found.length} found${more ? ", showing the 12 best." : "."}`)}</p>
          <Ads ads={found.slice(0, 12)} />
        </>
      ) : <p className="alert" role="status">{t("Ийм зар олдсонгүй. Төсвөө нэмэх эсвэл өөр марк сонгож үзээрэй.", "No ads match. Try a higher budget or another brand.")}</p>}
    </>
  );
}

export function About() {
  const { t } = useWords();
  const m = meta.metrics;
  const tenth = Math.round(m.within20 * 10);
  const levels: [Level, string][] = [["Өндөр", t("20-оос олон зартай", "20 or more ads")], ["Дунд", t("3–19 зартай", "3–19 ads")], ["Бага", t("1–2 зартай", "1–2 ads")]];
  const head = [t("Загвар", "Model"), "CV R²", "CV MAPE %", t("Тест R²", "Test R²"), t("Тест MAPE %", "Test MAPE %")];
  const score = [m.r2.toFixed(2), m.mape.toFixed(1), m.cvR2.toFixed(2), m.cvMape.toFixed(1), int(m.coverage * 100)];
  return (
    <>
      <h2>{t("Энэ үнэд хэр итгэж болох вэ?", "How far can you trust this price?")}</h2>
      <Panel>
        <Stats items={[
          [t(`10 зарын ${tenth}`, `${tenth} in 10 ads`), t("нь бидний тооцсон үнээс 20%-иас бага зөрсөн", "were within 20% of our estimate")],
          [`${int(m.medianApe)}%`, t("ердийн зөрүү (голч алдаа)", "typical (median) error")],
          [int(m.rows), t("зар дээр суралцсан, 2026 оны 11, 12-р сар", "ads used for training, November–December 2026")],
        ]} />
        <p className="note">{t("Программын урьд нь хараагүй зарууд дээр шалгасан үр дүн.", "Measured on ads the model had never seen.")}</p>
      </Panel>
      <Panel>
        <h3>{t("Түгээмэл машинд сайн, ховор машинд муу", "Good for common cars, weak for rare ones")}</h3>
        <p className="note">{t("Ижил машины зар олон байх тусам үнийг нь зөв тооцно.", "The more ads there are for a model, the better the estimate.")}</p>
        <Stats items={levels.map(([k, text]) => [`${int(m.levels[k])}%`, t(`ердийн зөрүү, ${text} загвар`, `typical error, models with ${text}`)])} />
      </Panel>
      <Panel>
        <h3>{t("Юуг мэдэхгүй вэ?", "What we cannot know")}</h3>
        <ul className="list">
          <li>{t("Машины эвдрэл, осол, засвар", "Damage, accidents and repairs")}</li>
          <li>{t("Тухайн үеийн ханш, эрэлтийн өөрчлөлт", "Changes in exchange rates and demand")}</li>
          <li>{t(<>Эцсийн тохирсон үнэ. Бид зөвхөн <b>зарын</b> үнэ дээр суралцсан</>, <>The final agreed price. We only learned from <b>asking</b> prices</>)}</li>
        </ul>
      </Panel>
      <Fold title={t("Мэргэжлийн хүнд: загвар, хэмжүүр", "For specialists: models and metrics")}>
        <ul className="list">
          <li>{t("Ансамбль: RandomizedSearchCV-ээр тааруулсан XGBoost, LightGBM, CatBoost-ийн дундаж", "Ensemble: average of XGBoost, LightGBM and CatBoost, tuned with RandomizedSearchCV")}</li>
          <li>{t("Monotonic хязгаарлалт: нас, гүйлт нэмэгдэхэд үнэ өсөхгүй", "Monotonic constraints: price never rises with age or mileage")}</li>
          <li>{t(`Mondrian conformal prediction: үнийн хүрээ, тестийн хамралт ${score[4]}% (зорилт 80%)`, `Mondrian conformal prediction: price ranges, ${score[4]}% test coverage (80% target)`)}</li>
          <li>{t("SHAP: үнэд юу нөлөөлснийг задална", "SHAP: explains what moved the price")}</li>
          <li>{t(`Тест: R² ${score[0]}, MAPE ${score[1]}%. Repeated 5×3 CV: log үнийн R² ${score[2]}, MAPE ${score[3]}%`, `Test: R² ${score[0]}, MAPE ${score[1]}%. Repeated 5×3 CV: R² on log price ${score[2]}, MAPE ${score[3]}%`)}</li>
        </ul>
        {([[t("Тааруулсан загварууд", "Tuned models"), m.tuned], [t("Анхны 7 загвар", "First 7 models"), m.baseline]] as const).map(([name, rows]) => (
          <div key={name}>
            <b>{name}</b>
            <div className="wide"><table>
              <thead><tr>{head.map((h) => <th key={h} scope="col">{h}</th>)}</tr></thead>
              <tbody>{rows.map(([n, ...xs]) => <tr key={n}><th scope="row">{n.startsWith("Ансамбль") ? t(n, "Ensemble (Voting)") : n}</th>{xs.map((x, i) => <td key={i}>{x.toFixed(2)}</td>)}</tr>)}</tbody>
            </table></div>
          </div>
        ))}
      </Fold>
    </>
  );
}
