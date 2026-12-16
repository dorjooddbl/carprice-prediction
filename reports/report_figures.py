"""Тайланд зориулсан нэмэлт график, шинжилгээ (notebook-ийн 01–14 графикаас гадна).

make_report.py энэ модулийн build()-ийг дуудаж, үр дүнгийн тоонуудыг тайланд шууд ашиглана.
Бие даан ажиллуулж болно:  python reports/report_figures.py
"""
import json
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from modeling import SCORING, MonoXGB, pipe  # noqa: E402
from predict import load_bundle  # noqa: E402
from preprocess import FEATURES, LABELS, add_features, clean, load_raw  # noqa: E402

FIG = ROOT / "reports" / "figures"
BLUE, ORANGE, GREEN, RED, GREY, AMBER = "#2f6db5", "#e07b39", "#2e9e5b", "#d1442f", "#9aa5b1", "#e0a030"
plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 110, "axes.spines.top": False,
                     "axes.spines.right": False})


def _save(name):
    plt.tight_layout()
    plt.savefig(FIG / f"{name}.png", dpi=150, bbox_inches="tight")
    plt.close()


# ---------------------------------------------------------------- Схемүүд
def _box(ax, x, y, w, h, text, color, fs=9.5, tc="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06",
                                fc=color, ec="none"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc, wrap=True)


def _arrow(ax, a, b, color="#55606c", style="-|>", rad=0.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=14, color=color, lw=1.4,
                                 connectionstyle=f"arc3,rad={rad}"))


def crisp_dm():
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.set_xlim(0, 12); ax.set_ylim(0, 4.4); ax.axis("off")
    steps = [("1. Бизнесийн\nойлголт", "Асуудал, зорилго,\nшаардлага"),
             ("2. Өгөгдлийн\nойлголт", "unegui.mn, 1,323 зар,\nчанарын шалгалт"),
             ("3. Өгөгдөл\nбэлтгэх", "Цэвэрлэгээ, шинж\nчанар, Pipeline"),
             ("4. Загварчлал", "7 алгоритм, monotonic,\nтааруулалт, ансамбль"),
             ("5. Үнэлгээ", "Repeated CV, тест,\nconformal, SHAP"),
             ("6. Хэрэгжүүлэлт", "Streamlit апп, тест,\nCI, байршуулалт")]
    cols = ["#1f4f8f", "#2f6db5", "#3f86d4", "#2e9e5b", "#e07b39", "#8e5bb5"]
    for i, ((t, d), c) in enumerate(zip(steps, cols)):
        x = 0.15 + i * 1.98
        _box(ax, x, 2.35, 1.7, 1.2, t, c, 10.5)
        ax.text(x + 0.85, 2.2, d, ha="center", va="top", fontsize=8.6, color="#333")
        if i < len(steps) - 1:
            _arrow(ax, (x + 1.72, 2.95), (x + 1.96, 2.95))
    _arrow(ax, (11.0, 1.4), (1.0, 1.4), color=GREY, rad=-0.08, style="-|>")
    ax.text(6, 0.25, "Үнэлгээний үр дүнгээр өмнөх үе шатууд руу буцаж сайжруулсан (давтамжтай процесс)",
            ha="center", fontsize=8.8, color="#555", style="italic")
    _save("20_crisp_dm")


def architecture():
    fig, ax = plt.subplots(figsize=(11, 6.2))
    ax.set_xlim(0, 12); ax.set_ylim(0, 7.2); ax.axis("off")
    # Сургалтын урсгал
    ax.text(0.2, 6.85, "Сургалтын урсгал (offline)", fontsize=10.5, weight="bold", color="#1f4f8f")
    tr = [(0.2, "data/\nunegui_cars.xlsx"), (2.55, "preprocess.py\nclean · add_features"),
          (4.9, "modeling.py\nMonoXGB/LGBM/Cat\nCV · conformal · SHAP"), (7.25, "notebook / train.py\nтааруулалт · ансамбль"),
          (9.6, "models/\ncar_price_model.joblib\nmetrics.json")]
    for i, (x, t) in enumerate(tr):
        _box(ax, x, 5.25, 2.1, 1.35, t, ["#5b6774", "#2f6db5", "#2f6db5", "#2e9e5b", "#e07b39"][i], 8.8)
        if i < len(tr) - 1:
            _arrow(ax, (x + 2.12, 5.92), (x + 2.33, 5.92))
    # Хэрэглээний урсгал
    ax.text(0.2, 4.35, "Хэрэглээний урсгал (online)", fontsize=10.5, weight="bold", color="#1f4f8f")
    _box(ax, 0.2, 2.55, 2.1, 1.4, "Хэрэглэгч\n(браузер)", "#5b6774", 9.5)
    _box(ax, 2.85, 2.55, 2.6, 1.4, "app/app.py\nStreamlit UI\n4 таб + хажуугийн самбар", "#8e5bb5", 8.8)
    _box(ax, 6.0, 3.35, 2.5, 0.9, "ad_parser.py\nхолбоос · текст задлах", "#3f86d4", 8.5)
    _box(ax, 6.0, 2.2, 2.5, 0.9, "predict.py\nүнэ · интервал · SHAP", "#2f6db5", 8.5)
    _box(ax, 9.05, 2.55, 2.6, 1.4, "Bundle (joblib)\nmodel · conformal\noptions · defaults · listings", "#e07b39", 8.5)
    _arrow(ax, (2.32, 3.25), (2.83, 3.25), style="<|-|>")
    _arrow(ax, (5.47, 3.55), (5.98, 3.8)); _arrow(ax, (5.47, 2.95), (5.98, 2.65))
    _arrow(ax, (8.52, 3.8), (9.03, 3.45)); _arrow(ax, (8.52, 2.65), (9.03, 3.0))
    _arrow(ax, (10.65, 5.23), (10.35, 3.97), color=GREY)
    # Чанарын баталгаа
    _box(ax, 0.2, 0.45, 5.4, 1.1, "tests/ — 24 pytest тест\n(цэвэрлэгээ · monotonic · SHAP · зар задлах · сургалт)", "#d9e2f3", 8.8, "#1c2733")
    _box(ax, 6.0, 0.45, 5.65, 1.1, ".github/workflows/tests.yml — GitHub Actions CI\npush / pull request бүрт Ubuntu + Python 3.12", "#d9e2f3", 8.8, "#1c2733")
    _save("21_architecture")


# ---------------------------------------------------------------- Өгөгдөл
def missing_values(raw):
    miss = raw.isna().mean().mul(100)
    miss = miss[miss > 0].sort_values()
    imp = raw["Таамгаар нөхсөн талбарууд"].dropna().str.split(";").explode().str.strip().value_counts().sort_values()
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.3))
    ax[0].barh(miss.index, miss.values, color=ORANGE)
    for i, v in enumerate(miss.values):
        ax[0].text(v + 0.8, i, f"{v:.1f}%", va="center", fontsize=8.5)
    ax[0].set(title="Түүхий өгөгдөл дэх хоосон утгын хувь", xlabel="Хоосон (%)", xlim=(0, max(miss) * 1.18))
    ax[1].barh(imp.index, imp.values, color=BLUE)
    for i, v in enumerate(imp.values):
        ax[1].text(v + 4, i, f"{v}", va="center", fontsize=8.5)
    ax[1].set(title="Цуглуулах үед таамгаар нөхсөн талбарууд", xlabel="Зарын тоо", xlim=(0, imp.max() * 1.15))
    _save("22_missing_values")
    return miss, imp


def import_status(df):
    grp = pd.cut(df.years_in_mn, [-1, 0, 2, 5, 10, 100], labels=["0 (Монголд\nунаагүй)", "1–2", "3–5", "6–10", "> 10"])
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
    data = [df.price[grp == g] / 1e6 for g in grp.cat.categories]
    ax[0].boxplot(data, tick_labels=list(grp.cat.categories), showfliers=False, patch_artist=True,
                  boxprops=dict(facecolor="#9fc5e8", edgecolor="#2f6db5"), medianprops=dict(color="#1c2733"))
    ax[0].set(title="Монголд байгаа хугацаагаар үнийн тархалт", xlabel="Монголд байгаа жил", ylabel="Үнэ (сая ₮)")
    # Ижил нас бүхий машинуудыг харьцуулах: насны бүлэг тус бүрт шинэ орж ирсэн ба унаж байсан
    ab = pd.cut(df.age, [0, 5, 10, 15, 40], labels=["≤ 5", "6–10", "11–15", "> 15"])
    new = df.years_in_mn == 0
    t = df.assign(ab=ab, new=new).groupby(["ab", "new"], observed=True).price.median().unstack() / 1e6
    x = np.arange(len(t))
    ax[1].bar(x - 0.2, t[True], 0.4, color=BLUE, label="Монголд унаагүй (2026 онд орж ирсэн)")
    ax[1].bar(x + 0.2, t[False], 0.4, color=GREY, label="Монголд унаж байсан")
    ax[1].set_xticks(x); ax[1].set_xticklabels(t.index)
    ax[1].set(title="Ижил насны машины медиан үнэ", xlabel="Машины нас (жил)", ylabel="Медиан үнэ (сая ₮)")
    ax[1].legend(frameon=False, fontsize=8.5)
    _save("23_import_status")
    return t


# ---------------------------------------------------------------- Загвар
def learning_curve_fig(df, best_params):
    from sklearn.model_selection import KFold, learning_curve
    X = add_features(df)[FEATURES]
    y = np.log(df.price.values)
    est = pipe(MonoXGB(random_state=42, n_jobs=1, **best_params["XGBoost"]))
    sizes, tr, va = learning_curve(est, X, y, train_sizes=np.linspace(0.15, 1.0, 6),
                                   cv=KFold(5, shuffle=True, random_state=42), scoring=SCORING["mape"], n_jobs=-1)
    tr, va = -tr, -va
    fig, ax = plt.subplots(figsize=(10, 4.4))
    for arr, c, lab in [(tr, ORANGE, "Сургалтын алдаа"), (va, BLUE, "Шалгалтын (CV) алдаа")]:
        ax.plot(sizes, arr.mean(1), "o-", color=c, lw=2, label=lab)
        ax.fill_between(sizes, arr.mean(1) - arr.std(1), arr.mean(1) + arr.std(1), color=c, alpha=.15)
    ax.set(title="Сургалтын муруй — тааруулсан monotonic XGBoost (5-fold)", xlabel="Сургалтын мөрийн тоо",
           ylabel="MAPE (%)")
    ax.legend(frameon=False)
    _save("24_learning_curve")
    return {"sizes": sizes.tolist(), "train": tr.mean(1).tolist(), "val": va.mean(1).tolist(),
            "val_std": va.std(1).tolist()}


def oof_residuals(L):
    r = (L.pred - L.price) / L.price * 100
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
    inside = (L.price >= L.low) & (L.price <= L.high)
    ax[0].scatter(L.pred[inside] / 1e6, r[inside], s=10, alpha=.5, color=BLUE, label="Интервал дотор")
    ax[0].scatter(L.pred[~inside] / 1e6, r[~inside], s=12, alpha=.7, color=RED, label="Интервалаас гадна")
    ax[0].axhline(0, color="k", lw=.8)
    ax[0].set(xscale="log", title="Out-of-fold алдаа ба таамагласан үнэ (бүх 1,318 зар)",
              xlabel="Таамагласан үнэ (сая ₮, log)", ylabel="(Таамаглал − Бодит) / Бодит, %", ylim=(-90, 200))
    ax[0].legend(frameon=False, fontsize=8.5)
    yb = pd.cut(L.year, [1989, 2005, 2010, 2015, 2020, 2026], labels=["≤2005", "2006–10", "2011–15", "2016–20", "2021–26"])
    ape = r.abs()
    t = pd.DataFrame({"yb": yb, "ape": ape}).groupby("yb", observed=True).ape.agg(["mean", "median"])
    x = np.arange(len(t))
    ax[1].bar(x - 0.2, t["mean"], 0.4, color=ORANGE, label="MAPE")
    ax[1].bar(x + 0.2, t["median"], 0.4, color=BLUE, label="Медиан APE")
    ax[1].set_xticks(x); ax[1].set_xticklabels(t.index)
    ax[1].set(title="Үйлдвэрлэсэн оны бүлгээр харьцангуй алдаа (OOF)", ylabel="%")
    ax[1].legend(frameon=False)
    _save("25_oof_residuals")
    return t


def brand_errors(L):
    r = (L.pred - L.price).abs() / L.price * 100
    cov = (L.price >= L.low) & (L.price <= L.high)
    t = (pd.DataFrame({"brand": L.brand, "ape": r, "cov": cov}).groupby("brand")
         .agg(n=("ape", "size"), mape=("ape", "mean"), med=("ape", "median"), cov=("cov", "mean"))
         .query("n >= 10").sort_values("n", ascending=False))
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
    tt = t.sort_values("med")
    ax[0].barh(tt.index, tt.med, color=BLUE)
    for i, (v, n) in enumerate(zip(tt.med, tt.n)):
        ax[0].text(v + 0.5, i, f"{v:.0f}%  (n={n})", va="center", fontsize=8)
    ax[0].set(title="Маркаар медиан харьцангуй алдаа (OOF, ≥10 зар)", xlabel="Медиан APE (%)", xlim=(0, tt.med.max() * 1.35))
    tc = t.sort_values("cov")
    ax[1].barh(tc.index, tc["cov"] * 100, color=[GREEN if v >= .75 else AMBER if v >= .6 else RED for v in tc["cov"]])
    ax[1].axvline(80, color="k", ls="--", lw=1)
    ax[1].set(title="Маркаар 80% интервалын бодит хамралт (OOF)", xlabel="Хамралт (%)", xlim=(0, 100))
    _save("26_brand_errors")
    return t


def partial_dependence(B, df):
    m = B["model"]
    X = add_features(df, B["brand_counts"], B["model_counts"])[FEATURES]
    Xs = X.sample(300, random_state=0)
    grids = {"age": np.arange(0, 26), "log_mileage": np.log1p(np.arange(0, 400_001, 20_000)),
             "years_in_mn": np.arange(0, 16), "engine": np.round(np.arange(1.0, 5.01, 0.25), 2)}
    fig, ax = plt.subplots(1, 4, figsize=(15, 3.8))
    out = {}
    for a, (f, g) in zip(ax, grids.items()):
        vals = []
        for v in g:
            Z = Xs.copy(); Z[f] = v
            vals.append(np.exp(m.predict(Z)).mean() / 1e6)
        xs = np.expm1(g) / 1000 if f == "log_mileage" else g
        a.plot(xs, vals, color=BLUE, lw=2.2)
        a.set(title=LABELS[f], ylabel="Дундаж таамаглал (сая ₮)" if f == "age" else "",
              xlabel={"age": "жил", "log_mileage": "мянган км", "years_in_mn": "жил", "engine": "литр"}[f])
        out[f] = (float(xs[0]), float(vals[0]), float(xs[-1]), float(vals[-1]))
    _save("27_partial_dependence")
    return out


def deal_distribution(L):
    d = (L.price / L.pred - 1) * 100
    cheap, exp = L.price < L.low, L.price > L.high
    fig, ax = plt.subplots(figsize=(11, 4.2))
    bins = np.arange(-80, 151, 5)
    ax.hist(d[~cheap & ~exp], bins=bins, color=AMBER, alpha=.85, label=f"Зах зээлийн үнэд ({(~cheap & ~exp).mean():.0%})")
    ax.hist(d[cheap], bins=bins, color=GREEN, alpha=.9, label=f"Хямд — интервалын доод хязгаараас доош ({cheap.mean():.0%})")
    ax.hist(d[exp], bins=bins, color=RED, alpha=.85, label=f"Үнэтэй — дээд хязгаараас дээш ({exp.mean():.0%})")
    ax.axvline(0, color="k", lw=.8)
    ax.set(title="Зарын үнэ out-of-fold таамаглалаас хэдэн хувиар зөрж буй тархалт", xlabel="(Зарын үнэ / Таамаглал − 1), %",
           ylabel="Зарын тоо", xlim=(-80, 150))
    ax.legend(frameon=False, fontsize=8.5)
    _save("28_deal_distribution")
    return {"cheap": float(cheap.mean()), "fair": float((~cheap & ~exp).mean()), "exp": float(exp.mean()),
            "n_cheap": int(cheap.sum()), "n_exp": int(exp.sum())}


def interval_widths(B):
    c = B["conformal"]
    edges = np.exp(np.array(c["edges"])) / 1e6
    labs = []
    for a, b in zip(edges[:-1], edges[1:]):
        labs.append(f"< {b:.0f}" if not np.isfinite(a) or a == 0 else (f"> {a:.0f}" if not np.isfinite(b) else f"{a:.0f}–{b:.0f}"))
    lo = (np.exp(c["lo"]) - 1) * 100
    hi = (np.exp(c["hi"]) - 1) * 100
    fig, ax = plt.subplots(figsize=(10, 3.8))
    x = np.arange(len(lo))
    ax.bar(x, hi, color=RED, alpha=.75, label="Дээд хязгаар (+%)")
    ax.bar(x, lo, color=GREEN, alpha=.75, label="Доод хязгаар (−%)")
    for i in x:
        ax.text(i, hi[i] + 2, f"+{hi[i]:.0f}%", ha="center", fontsize=9)
        ax.text(i, lo[i] - 6, f"{lo[i]:.0f}%", ha="center", fontsize=9)
    ax.axhline(0, color="k", lw=.8)
    ax.set_xticks(x); ax.set_xticklabels([f"Сегмент {i + 1}\n{l} сая ₮" for i, l in enumerate(labs)])
    ax.set(title="Апп-д ашиглаж буй 80% conformal интервал (бүх өгөгдлөөр тохируулсан)", ylabel="Таамаглалаас зөрөх %",
           ylim=(lo.min() - 15, hi.max() + 12))
    ax.legend(frameon=False, loc="upper left", fontsize=8.5)
    _save("29_interval_widths")
    return labs, lo, hi


def build():
    raw = pd.read_excel(ROOT / "data" / "unegui_cars.xlsx")
    df = clean(load_raw(ROOT / "data" / "unegui_cars.xlsx"))
    dff = add_features(df)
    B = load_bundle()
    best_params = json.loads((ROOT / "models" / "metrics.json").read_text(encoding="utf-8"))["best_params"]
    crisp_dm(); architecture()
    S = {}
    S["missing"], S["imputed"] = missing_values(raw)
    S["import"] = import_status(dff)
    S["learning"] = learning_curve_fig(df, best_params)
    S["oof_year"] = oof_residuals(B["listings"])
    S["brand"] = brand_errors(B["listings"])
    S["pdp"] = partial_dependence(B, df)
    S["deals"] = deal_distribution(B["listings"])
    S["intervals"] = interval_widths(B)
    return S


if __name__ == "__main__":
    s = build()
    print({k: (v if isinstance(v, dict) else type(v).__name__) for k, v in s.items()})
