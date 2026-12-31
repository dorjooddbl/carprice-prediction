import type { NextConfig } from "next";
import { API } from "./lib/site";

// Хаяггүй бол сайт угсрагдсан ч үнэ гарахгүй тул Vercel дээр шууд зогсооно
if (process.env.VERCEL && !process.env.API_URL) throw new Error("API_URL өгөөгүй байна. Settings → Environment Variables-д Python API-ийн хаягийг нэмнэ үү (DEPLOY.md).");

const config: NextConfig = {
  poweredByHeader: false,
  // Хөтөч зөвхөн энэ сайттай ярина; /api хүсэлтийг Python API руу дамжуулна (api/server.py)
  rewrites: async () => [{ source: "/api/:path*", destination: `${API}/api/:path*` }],
  // Хуваалцах зургийн фонт, зургийг серверийн багцад оруулна
  outputFileTracingIncludes: { "/og": ["./app/og/*.ttf", "./public/logo.svg", "./public/art/*.svg"] },
};
export default config;
