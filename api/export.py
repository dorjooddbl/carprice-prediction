"""Дэлгэцэд хэрэгтэй тогтмол өгөгдлийг web/data/meta.json руу гаргана.

Машины жагсаалт, сонголтууд, хямд зар, загварын хэмжүүр сайттай хамт очдог тул эхний дэлгэц API-г хүлээхгүй.
Загвар эсвэл өгөгдөл шинэчлэх бүрд дахин ажиллуулна:  python api/export.py
"""
import json

import pandas as pd

from server import CHOICES, MAX_KM, ROOT, THIS_YEAR, ad, bundle, missing, reliability

OTHER = "Бусад"
OUT = ROOT / "web" / "data" / "meta.json"


def below_market(L, spread=2, least=3):
    """Ойролцоо зарын голч үнэ, хямд биш бол NaN. Загвар ганцаараа алдсан байж болох тул бодит заруудаар давхар шалгана: ижил загварын ойролцоо онтой (±2 жил)
    дор хаяж 3 өөр зарын голч үнээс 10%-иас илүү хямд байх ёстой."""
    ok = []
    for x in L.itertuples():
        near = L[(L.brand == x.brand) & (L.model == x.model) & ((L.year - x.year).abs() <= spread) & (L.index != x.Index)]
        typical = near.price.median() if len(near) >= least else float("nan")
        ok.append(typical if x.price < typical * 0.9 else float("nan"))
    return pd.Series(ok, index=L.index)


def build():
    L, opt = bundle["listings"], bundle["options"]
    n = L.groupby(["brand", "model"]).size().to_dict()
    keys = sorted(((b, m) for b, ms in opt["brand_models"].items() for m in ms), key=lambda k: (-n.get(k, 0), k))
    cars = []
    for b, m in keys:
        X = L[(L.brand == b) & (L.model == m)]
        km = X.mileage.median()
        cars.append({"brand": b, "model": m, "n": len(X), "year": int(X.year.median()) if len(X) else 2015,
                     "mileage": 120_000 if missing(km) else int(round(km / 5000) * 5000),
                     "years": [int(X.year.min()), int(X.year.max())] if len(X) else [2015, 2015],
                     "usual": {k: v for k, v in bundle["defaults"].get(f"{b} {m}", {}).items() if not missing(v)}})
    D = L[(L.price < L.low) & (L.model != OTHER)]
    # Хэдэн хувь хямдыг хэтрүүлэхгүйн тулд загварын үнэ, бодит зарын голч хоёрын багаар нь тооцно
    typical = below_market(L)[D.index].dropna()
    D = D.loc[typical.index].assign(pred=lambda d: d.pred.clip(upper=typical))
    D = D.assign(g=D.price / D.pred).sort_values("g", kind="stable")
    M = json.loads((ROOT / "models" / "metrics.json").read_text(encoding="utf-8"))
    tm, cv = M["test_metrics"], next(x for x in M["tuned_results"] if x["Загвар"] == M["selected_model"])
    table = lambda rows: [[x["Загвар"], *(round(x[k], 4) for k in ("CV R²", "CV MAPE %", "Тест R2", "Тест MAPE %"))] for x in rows]  # noqa: E731
    levels = {}
    for k in n:
        q = reliability(*k, bundle)
        levels.setdefault(q["level"], round(q["median_ape"], 2))
    return {"thisYear": THIS_YEAR, "maxKm": MAX_KM, "options": {f: opt[f] for f in CHOICES}, "cars": cars,
            "deals": [ad(x) for x in D.itertuples()],
            "metrics": {"within20": M["within"]["20"], "medianApe": tm["Медиан APE %"], "rows": M["n_rows"], "r2": tm["R2"],
                        "mape": tm["MAPE %"], "coverage": M["conformal"]["test_coverage"], "cvR2": cv["CV R²"], "cvMape": cv["CV MAPE %"],
                        "levels": levels, "tuned": table(M["tuned_results"]), "baseline": table(M["baseline_results"])}}


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {OUT.stat().st_size / 1024:.0f} KB")
