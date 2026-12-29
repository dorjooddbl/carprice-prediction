import type { NextConfig } from "next";
import { API } from "./lib/site";

const config: NextConfig = {
  poweredByHeader: false,
  // Хөтөч зөвхөн энэ сайттай ярина; /api хүсэлтийг Python API руу дамжуулна (api/server.py)
  rewrites: async () => [{ source: "/api/:path*", destination: `${API}/api/:path*` }],
  // Хуваалцах зургийн фонт, зургийг серверийн багцад оруулна
  outputFileTracingIncludes: { "/og": ["./app/og/*.ttf", "./public/logo.svg", "./public/art/*.svg"] },
};
export default config;
