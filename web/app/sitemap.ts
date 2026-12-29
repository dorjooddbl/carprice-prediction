import type { MetadataRoute } from "next";
import { slug } from "@/lib/cars";
import { PAGE_CARS, SOLID } from "@/lib/pages";
import { SITE } from "@/lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  return ["/", "/cars", ...PAGE_CARS.filter((c) => c.n >= SOLID).map((c) => `/${slug(c)}`)].map((p) => ({ url: new URL(p, SITE).href }));
}
