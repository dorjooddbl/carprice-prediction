import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { CarPage } from "@/components/car-page";
import { newCar, readQuery, slug, type Query } from "@/lib/cars";
import { words } from "@/lib/i18n-core";
import { carBySlug, PAGE_CARS, pageOf, SOLID } from "@/lib/pages";

type Props = { params: Promise<{ car: string }>; searchParams: Promise<Query> };

async function load({ params, searchParams }: Props) {
  const info = carBySlug((await params).car);
  if (!info) notFound();
  return { info, page: pageOf(info)!, look: readQuery(await searchParams) };
}

export async function generateMetadata(props: Props): Promise<Metadata> {
  const { info, page, look: { lang } } = await load(props);
  const { t, label, mil } = words(lang);
  const path = `/${slug(info)}`, en = `${path}?lang=en`, here = lang === "en" ? en : path;
  const [, , price] = page.years.find((y) => y[0] === info.year)!;
  const title = t(`${label(info)} үнэ: ${info.year} он ${mil(price)} орчим`, `${label(info)} price in Mongolia: about ${mil(price)} (${info.year})`);
  const description = t(`${label(info)} машины он бүрийн зах зээлийн үнэ, ${info.n} бодит зар. Өөрийн машинаа үнэгүй бодуулаарай.`,
    `Market price of the ${label(info)} by year, with ${info.n} real ${info.n === 1 ? "ad" : "ads"}. Price your own car for free.`);
  const image = { url: `/og?car=${slug(info)}${lang === "en" ? "&lang=en" : ""}`, width: 1200, height: 630 };
  return {
    title, description, alternates: { canonical: here, languages: { mn: path, en } },
    openGraph: { title, description, url: here, siteName: t("Тах", "Takh"), type: "website", images: [image] },
    twitter: { card: "summary_large_image" },
    robots: info.n < SOLID ? { index: false, follow: true } : undefined,
  };
}

export default async function Page(props: Props) {
  const { info, page, look } = await load(props);
  const usual = newCar(info);
  const near = (a: { year: number; mileage: number | null }) => Math.abs(a.year - usual.year) * 50_000 + Math.abs((a.mileage ?? usual.mileage) - usual.mileage);
  return (
    <CarPage start={{ lang: look.lang, theme: look.theme }} info={info} years={page.years} dots={page.ads.map((a) => [a.year, a.price])}
      ads={[...page.ads].sort((a, b) => near(a) - near(b)).slice(0, 8)} others={PAGE_CARS.filter((c) => c.brand === info.brand && c !== info).slice(0, 8)} />
  );
}
