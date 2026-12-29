import type { Metadata } from "next";
import { AllCars } from "@/components/car-page";
import { readQuery, type Query } from "@/lib/cars";
import { words } from "@/lib/i18n-core";
import { PAGE_CARS } from "@/lib/pages";

type Props = { searchParams: Promise<Query> };

export async function generateMetadata({ searchParams }: Props): Promise<Metadata> {
  const { lang } = readQuery(await searchParams), { t } = words(lang);
  return {
    title: t("Бүх машины үнэ | Тах", "Prices for every car | Takh"),
    description: t(`Монголд зарагдаж буй ${PAGE_CARS.length} загварын машины үнэ, он бүрээр.`, `Prices by year for ${PAGE_CARS.length} car models sold in Mongolia.`),
    alternates: { canonical: lang === "en" ? "/cars?lang=en" : "/cars", languages: { mn: "/cars", en: "/cars?lang=en" } },
    openGraph: { images: [{ url: `/og${lang === "en" ? "?lang=en" : ""}`, width: 1200, height: 630 }] },
  };
}

export default async function Page({ searchParams }: Props) {
  const { lang, theme } = readQuery(await searchParams);
  const brands = [...new Set(PAGE_CARS.map((c) => c.brand))].sort().map((b): [string, typeof PAGE_CARS] => [b, PAGE_CARS.filter((c) => c.brand === b)]);
  return <AllCars start={{ lang, theme }} brands={brands} />;
}
