import type { Metadata } from "next";
import { App } from "@/components/app";
import { readQuery, type Query } from "@/lib/cars";
import { words } from "@/lib/i18n-core";

type Props = { searchParams: Promise<Query> };

/** Хуваалцсан холбоосын урьдчилсан харагдац (Facebook, Messenger) машины нэртэй гарна */
export async function generateMetadata({ searchParams }: Props): Promise<Metadata> {
  const { lang, car } = readQuery(await searchParams);
  const { t, title } = words(lang);
  const about = t("Хоёр асуултад хариулаад машиныхаа зах зээлийн үнийг мэдээрэй.", "Answer two questions and get a car's market price in Mongolia.");
  const name = car ? t(`${title(car)}: хэдэн төгрөгийн үнэтэй вэ?`, `${title(car)}: what is it worth?`) : t("Тах: машины үнэ мэдэх", "Takh: car prices in Mongolia");
  return { title: name, description: about, openGraph: { title: name, description: about, siteName: t("Тах", "Takh"), type: "website" } };
}

export default async function Page({ searchParams }: Props) {
  return <App start={readQuery(await searchParams)} />;
}
