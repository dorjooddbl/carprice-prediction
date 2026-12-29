import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { ImageResponse } from "next/og";
import type { NextRequest } from "next/server";
import { judge, newCar, readQuery, shape } from "@/lib/cars";
import { millions, words } from "@/lib/i18n-core";
import { carBySlug, pageOf } from "@/lib/pages";
import { API } from "@/lib/site";
import type { Car, Range } from "@/lib/types";

// Facebook, Messenger-т харагдах 1200×630 карт. Бичвэр бүр readQuery-ээр шалгагдсан утгаас бүрдэнэ.
const svg = (data: Buffer) => `data:image/svg+xml;base64,${data.toString("base64")}`;
const art = async (name: string) => svg(await readFile(join(process.cwd(), "public/art", `${name}.svg`)));
const fonts = Promise.all(([500, 800] as const).map(async (weight) => ({ name: "Golos", weight, data: await readFile(join(process.cwd(), "app/og", `Golos-${weight}.ttf`)) })));

async function priceOf(car: Car): Promise<Range | null> {
  try {
    const r = await fetch(`${API}/api/prices`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ cars: [car] }), signal: AbortSignal.timeout(6000) });
    return r.ok ? (await r.json()).prices[0] : null;
  } catch { return null; }
}

export async function GET(req: NextRequest) {
  const q = Object.fromEntries(req.nextUrl.searchParams);
  const { lang, car: shared, ask } = readQuery(q);
  const { t, label, km } = words(lang);
  const info = q.car ? carBySlug(q.car) : undefined;
  const row = info && pageOf(info)!.years.find((y) => y[0] === info.year);
  const car = info ? newCar(info) : shared;
  const r = row ? { price: row[2], low: row[3], high: row[4] } : car && (await priceOf(car));
  const [logo, hills, ger, ride] = await Promise.all([readFile(join(process.cwd(), "public/logo.svg")).then(svg), art("hills-dark"), art("ger-dark"), art(`${car ? shape(car) : "family"}-one`)]);
  // Фонтод ₮ тэмдэг байхгүй тул үгээр бичнэ
  const unit = t("сая төгрөг", "million MNT");
  const verdict = r && ask ? { good: [t("Хямд", "Good price"), "#c9f2d3", "#0a5a2c"], fair: [t("Боломжийн", "Fair price"), "#e6ebe8", "#33473f"], bad: [t("Үнэтэй", "Overpriced"), "#ffd9cf", "#8f2417"] }[judge(ask, r)] : null;
  const name = car ? label(car) : t("Энэ машин хэдэн төгрөгийн үнэтэй вэ?", "What is this car really worth?");
  const image = new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", position: "relative", background: "linear-gradient(#052019, #1c6b51)", color: "#f1faf5", fontFamily: "Golos", padding: "44px 60px" }}>
        <img src={hills} width={1200} height={170} style={{ position: "absolute", left: 0, bottom: 86 }} />
        <img src={ger} width={140} height={90} style={{ position: "absolute", left: 640, bottom: 96 }} />
        <div style={{ position: "absolute", left: 0, bottom: 0, width: 1200, height: 88, background: "#14201b", display: "flex" }} />
        {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((i) => <div key={i} style={{ position: "absolute", left: i * 104, bottom: 22, width: 60, height: 8, background: "#ff8a1f" }} />)}
        <img src={ride} width={284} height={128} style={{ position: "absolute", right: 60, bottom: 42 }} />
        <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
          <img src={logo} width={64} height={64} />
          <div style={{ fontSize: 40, fontWeight: 800 }}>{t("Тах", "Takh")}</div>
          <div style={{ fontSize: 26, color: "#a3c0b3", marginLeft: 6 }}>{t("Машины зах зээлийн үнэ", "Car prices in Mongolia")}</div>
        </div>
        <div style={{ display: "flex", fontSize: car ? (name.length > 24 ? 52 : 64) : 72, fontWeight: 800, lineHeight: 1.1, marginTop: 34, maxWidth: 1080 }}>{name}</div>
        <div style={{ display: "flex", fontSize: 32, color: "#cfe6da", marginTop: 8 }}>{car ? `${car.year}${t(" он", "")}, ${km(car.mileage)}` : t("Хоёр асуултад хариулаад үнийг нь мэдээрэй", "Answer two questions to find out")}</div>
        {r ? (
          <div style={{ display: "flex", alignItems: "center", gap: 28, marginTop: 26 }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 16, background: "#fff", color: "#0b2e22", border: "6px solid #0b2e22", borderRadius: 20, padding: "8px 34px 14px", boxShadow: "0 0 0 5px #fff" }}>
              <div style={{ fontSize: 100, fontWeight: 800, lineHeight: 1 }}>{millions(r.price)}</div>
              <div style={{ fontSize: 36, fontWeight: 800 }}>{unit}</div>
            </div>
            {verdict && (
              <div style={{ display: "flex", flexDirection: "column", background: verdict[1], color: verdict[2], borderRadius: 18, padding: "14px 26px" }}>
                <div style={{ fontSize: 36, fontWeight: 800 }}>{verdict[0]}</div>
                <div style={{ fontSize: 25 }}>{t(`Зарын үнэ ${millions(ask!)} сая`, `Asking ${millions(ask!)}M`)}</div>
              </div>
            )}
          </div>
        ) : null}
        {r && <div style={{ display: "flex", fontSize: 27, marginTop: 22, color: "#cfe6da" }}>{`${t("Ердийн хүрээ", "Usual range")}: ${millions(r.low)}–${millions(r.high)} ${unit}`}</div>}
      </div>
    ),
    { width: 1200, height: 630, fonts: (await fonts).map((f) => ({ ...f, style: "normal" as const })) },
  );
  // Үнэ гараагүй карт удаан хадгалагдах ёсгүй
  image.headers.set("Cache-Control", car && !r ? "no-store" : "public, max-age=3600, s-maxage=86400");
  return image;
}
