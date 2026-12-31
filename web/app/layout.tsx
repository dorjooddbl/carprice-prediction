import type { Metadata, Viewport } from "next";
import localFont from "next/font/local";
import type { ReactNode } from "react";
import { SITE } from "@/lib/site";
import "./globals.css";

const golos = localFont({ src: "./GolosText.ttf", weight: "400 900", variable: "--font", display: "swap" });
export const metadata: Metadata = { metadataBase: SITE };
export const viewport: Viewport = { themeColor: "#071c15", viewportFit: "cover" };

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="mn" className={golos.variable}><body>{children}</body></html>;
}
