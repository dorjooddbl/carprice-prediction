import type { Metadata } from "next";
import { App } from "@/components/app";
import { carQuery, readQuery, type Query } from "@/lib/cars";
import { words } from "@/lib/i18n-core";

type Props = { searchParams: Promise<Query> };

/** Хуваалцсан холбоосын урьдчилсан харагдац (Facebook, Messenger) машины нэр, үнэтэй зурагтай гарна */
export async function generateMetadata({ searchParams }: Props): Promise<Metadata> {
  const { lang, car, ask } = readQuery(await searchParams);
  const { t, title } = words(lang);
  const about = t("Хоёр асуултад хариулаад машиныхаа зах зээлийн үнийг мэдээрэй.", "Answer two questions and get a car's market price in Mongolia.");
  const name = car ? t(`${title(car)}: хэдэн төгрөгийн үнэтэй вэ?`, `${title(car)}: what is it worth?`) : t("Тах: машины үнэ мэдэх", "Takh: car prices in Mongolia");
  const q = car ? carQuery(car, ask) : new URLSearchParams();
  if (lang === "en") q.set("lang", "en");
  const image = { url: q.size ? `/og?${q}` : "/og", width: 1200, height: 630 };
  return {
    title: name, description: about, openGraph: { title: name, description: about, siteName: t("Тах", "Takh"), type: "website", images: [image] },
    twitter: { card: "summary_large_image" },
    // Тухайн нэг машины холбоос хайлтад хэрэггүй. canonical тавибал Facebook өөр хуудасны зургийг авна.
    robots: car ? { index: false, follow: true } : undefined,
  };
}

export default async function Page({ searchParams }: Props) {
  return <App start={readQuery(await searchParams)} />;
}
