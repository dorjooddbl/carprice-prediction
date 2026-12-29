"use client";
import { useState, type PointerEvent } from "react";
import { useWords } from "@/lib/i18n";
import type { YearRow } from "@/lib/pages";
import { ticks, useWidth } from "./curve";

const H = 320, L = 62, R = 16, T = 34, B = 30;
const path = (ps: [number, number][]) => ps.map(([a, b], i) => `${i ? "L" : "M"}${a.toFixed(1)} ${b.toFixed(1)}`).join("");

/** Он бүрийн тооцсон үнэ (шугам), ердийн хүрээ (зурвас), бодит зарууд (цэг) */
export function YearChart({ rows, ads }: { rows: YearRow[]; ads: [year: number, price: number][] }) {
  const { t, mil, millions } = { ...useWords(), millions: (v: number) => +(v / 1e6).toFixed(1) };
  const [svg, W] = useWidth();
  const [at, setAt] = useState<number | null>(null);
  const first = rows[0][0], last = rows[rows.length - 1][0];
  const top = Math.max(...rows.map((r) => r[4]), ...ads.map((a) => a[1])) * 1.05;
  const x = (y: number) => L + 10 + ((y - first) / (last - first)) * (W - L - R - 20);
  const y = (p: number) => H - B - (p / top) * (H - T - B);
  const move = (e: PointerEvent<SVGSVGElement>) => {
    const px = ((e.clientX - e.currentTarget.getBoundingClientRect().left) / e.currentTarget.clientWidth) * W;
    setAt(rows.reduce((best, r, i) => (Math.abs(x(r[0]) - px) < Math.abs(x(rows[best][0]) - px) ? i : best), 0));
  };
  const every = Math.max(1, Math.ceil((last - first) / (W < 480 ? 5 : 10)));
  const now = at === null ? null : rows[at];
  const wide = 236;
  return (
    <figure className="years">
      <figcaption>
        <span><i className="k-line" />{t("Тооцсон үнэ", "Our estimate")}</span><span><i className="k-band" />{t("Ердийн хүрээ", "Usual range")}</span><span><i className="k-dot" />{t("Бодит зар", "Real ad")}</span>
      </figcaption>
      <svg ref={svg} className="curve" style={{ height: H }} viewBox={`0 0 ${W} ${H}`} onPointerMove={move} onPointerDown={move} onPointerLeave={() => setAt(null)} role="img"
        aria-label={t(`${first} онд ${mil(rows[0][2])}, ${last} онд ${mil(rows[rows.length - 1][2])}`, `${mil(rows[0][2])} for ${first}, ${mil(rows[rows.length - 1][2])} for ${last}`)}>
        {ticks(0, top, 4).map((v) => <g key={v}><line className="grid" x1={L} x2={W - R} y1={y(v)} y2={y(v)} /><text x={L - 8} y={y(v) + 4} textAnchor="end">{t(`${millions(v)} сая`, `${millions(v)}M`)}</text></g>)}
        {rows.filter((r) => (last - r[0]) % every === 0).map((r) => <text key={r[0]} x={x(r[0])} y={H - 6} textAnchor="middle">{r[0]}</text>)}
        <path className="band" d={`${path(rows.map((r) => [x(r[0]), y(r[4])]))}${path([...rows].reverse().map((r) => [x(r[0]), y(r[3])])).replace("M", "L")}Z`} />
        {ads.map(([a, p], i) => <circle key={i} className="ad" cx={x(a)} cy={y(p)} r="4" />)}
        <path className="line" d={path(rows.map((r) => [x(r[0]), y(r[2])]))} />
        {now && (
          <g className="tip">
            <line x1={x(now[0])} x2={x(now[0])} y1={T} y2={H - B} />
            <circle cx={x(now[0])} cy={y(now[2])} r="5" fill="var(--brand)" stroke="var(--panel)" strokeWidth="2" />
            <g transform={`translate(${Math.max(0, Math.min(W - wide, x(now[0]) - wide / 2))} 0)`}>
              <rect width={wide} height="26" rx="7" />
              <text x={wide / 2} y="18" textAnchor="middle">{t(`${now[0]} он: ${mil(now[2])}`, `${now[0]}: ${mil(now[2])}`)}{(() => { const n = ads.filter((a) => a[0] === now[0]).length; return t(`, ${n} зар`, `, ${n} ${n === 1 ? "ad" : "ads"}`); })()}</text>
            </g>
          </g>
        )}
      </svg>
    </figure>
  );
}
