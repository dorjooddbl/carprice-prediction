"use client";
import { useEffect, useRef, useState, type PointerEvent } from "react";
import { useWords } from "@/lib/i18n";

const H = 280, L = 62, R = 14, T = 26, B = 30;

export function ticks(lo: number, hi: number, about: number) {
  const raw = (hi - lo) / about, p = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((k) => k * p).find((s) => s >= raw)!;
  const out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step / 1e6; v += step) out.push(v);
  return out;
}

/** Дэлгэцийн өргөнөөр зурна: утсан дээр бичиг жижгэрэхгүй */
export function useWidth() {
  const svg = useRef<SVGSVGElement>(null);
  const [W, setW] = useState(720);
  useEffect(() => {
    const watch = new ResizeObserver(([e]) => { if (e.contentRect.width > 0) setW(Math.round(e.contentRect.width)); });
    watch.observe(svg.current!);
    return () => watch.disconnect();
  }, []);
  return [svg, W] as const;
}

/** Гүйлт нэмэгдэхэд үнэ буурах муруй. Заавал хулгана аваачих албагүй, хуруугаар ч болно. */
export function Curve({ points, now }: { points: [number, number][]; now: number }) {
  const { t, mil } = useWords();
  const [hover, setHover] = useState<number | null>(null);
  const [svg, W] = useWidth();
  const prices = points.map((p) => p[1]);
  const pad = (Math.max(...prices) - Math.min(...prices)) * 0.12 || 1e6;
  const lo = Math.max(0, Math.min(...prices) - pad), hi = Math.max(...prices) + pad, far = points[points.length - 1][0];
  const x = (km: number) => L + (km / far) * (W - L - R);
  const y = (p: number) => H - B - ((p - lo) / (hi - lo)) * (H - T - B);
  const move = (e: PointerEvent<SVGSVGElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const km = ((((e.clientX - box.left) / box.width) * W - L) / (W - L - R)) * far;
    setHover(points.reduce((best, p, i) => (Math.abs(p[0] - km) < Math.abs(points[best][0] - km) ? i : best), 0));
  };
  const mine = points.find((p) => p[0] === now) ?? points[0];
  const tip = hover === null ? null : points[hover];
  const right = x(mine[0]) < W * 0.7;
  return (
    <svg ref={svg} className="curve" viewBox={`0 0 ${W} ${H}`} onPointerMove={move} onPointerDown={move} onPointerLeave={() => setHover(null)} role="img"
      aria-label={t(`Гүйлт 0 км үед ${mil(points[0][1])}, ${far / 1000} мянган км үед ${mil(prices[prices.length - 1])}`, `${mil(points[0][1])} at 0 km, ${mil(prices[prices.length - 1])} at ${far / 1000} thousand km`)}>
      {ticks(lo, hi, 4).map((v) => (
        <g key={v}><line className="grid" x1={L} x2={W - R} y1={y(v)} y2={y(v)} /><text x={L - 8} y={y(v) + 4} textAnchor="end">{t(`${+(v / 1e6).toFixed(2)} сая`, `${+(v / 1e6).toFixed(2)}M`)}</text></g>
      ))}
      {ticks(0, far, W < 480 ? 2 : 4).map((v) => <text key={v} x={x(v)} y={H - 6} textAnchor={!v ? "start" : v > far * 0.95 ? "end" : "middle"}>{t(`${v / 1000} мян.км`, `${v / 1000}k km`)}</text>)}
      <path className="line" d={points.map((p, i) => `${i ? "L" : "M"}${x(p[0]).toFixed(1)} ${y(p[1]).toFixed(1)}`).join("")} />
      <circle cx={x(mine[0])} cy={y(mine[1])} r="8" fill="#ff8a1f" stroke="#0b2e22" strokeWidth="2" />
      {!tip && <text className="mine" x={x(mine[0]) + (right ? 12 : -12)} y={y(mine[1]) - 12} textAnchor={right ? "start" : "end"}>{t("Таны машин", "Your car")}</text>}
      {tip && (
        <g className="tip">
          <line x1={x(tip[0])} x2={x(tip[0])} y1={T} y2={H - B} />
          <circle cx={x(tip[0])} cy={y(tip[1])} r="5" fill="var(--brand)" stroke="var(--panel)" strokeWidth="2" />
          <g transform={`translate(${Math.max(L, Math.min(W - R - 210, x(tip[0]) - 105))} 0)`}>
            <rect width="210" height="26" rx="7" /><text x="105" y="18" textAnchor="middle">{t(`${tip[0] / 1000} мянган км: ${mil(tip[1])}`, `${tip[0] / 1000}k km: ${mil(tip[1])}`)}</text>
          </g>
        </g>
      )}
    </svg>
  );
}
