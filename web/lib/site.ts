/** Python API-ийн хаяг. Хөтөч түүнтэй шууд ярихгүй, сайт дамжуулна. */
export const API = (process.env.API_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

const host = process.env.VERCEL_PROJECT_PRODUCTION_URL;
/** Сайтын бүтэн хаяг: хуваалцах зураг, sitemap-д хэрэгтэй */
export const SITE = new URL(process.env.SITE_URL ?? (host ? `https://${host}` : "http://localhost:3000"));
