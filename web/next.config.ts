import type { NextConfig } from "next";

// Хөтөч зөвхөн энэ сайттай ярина; /api хүсэлтийг Python API руу дамжуулна (api/server.py)
const api = (process.env.API_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

const config: NextConfig = {
  poweredByHeader: false,
  rewrites: async () => [{ source: "/api/:path*", destination: `${api}/api/:path*` }],
};
export default config;
