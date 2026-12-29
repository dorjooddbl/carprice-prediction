"""
Загварчлалын туслах модуль:
  * Monotonic хязгаарлалттай XGBoost / LightGBM / CatBoost
  * Repeated K-Fold үнэлгээ
  * Mondrian conformal prediction — үнийн сегмент бүрт тохирсон таамаглалын интервал
  * SHAP утга (модны загваруудын native TreeSHAP) — эх шинж чанар руу нэгтгэсэн
"""
import numpy as np
import pandas as pd
import xgboost as xgb
from catboost import CatBoostRegressor, Pool
from lightgbm import LGBMRegressor
from pandas.api.types import is_numeric_dtype
from sklearn.ensemble import VotingRegressor
from sklearn.metrics import make_scorer, mean_absolute_percentage_error
from sklearn.model_selection import RepeatedKFold, cross_validate
from sklearn.pipeline import Pipeline

from preprocess import FEATURES, MONOTONE, make_cat_preprocessor, make_preprocessor, original_feature


def mono_of(col):
    return MONOTONE.get(original_feature(col), 0)


# ---------------------------------------------------------------- Загварууд
class MonoXGB(xgb.XGBRegressor):
    """Нас, гүйлт өсөхөд үнэ заавал буурах XGBoost."""

    def fit(self, X, y, **kw):
        self.set_params(monotone_constraints="(" + ",".join(str(mono_of(c)) for c in X.columns) + ")")
        self.columns_ = list(X.columns)
        return super().fit(np.asarray(X, dtype=float), y, **kw)

    def predict(self, X, **kw):
        return super().predict(np.asarray(X, dtype=float), **kw)

    def contributions(self, X):
        return self.get_booster().predict(xgb.DMatrix(np.asarray(X, dtype=float)), pred_contribs=True)


class MonoLGBM(LGBMRegressor):
    def fit(self, X, y, **kw):
        self.set_params(monotone_constraints=[mono_of(c) for c in X.columns])
        self.columns_ = list(X.columns)
        return super().fit(np.asarray(X, dtype=float), y, **kw)

    def predict(self, X, **kw):
        return super().predict(np.asarray(X, dtype=float), **kw)

    def contributions(self, X):
        return super().predict(np.asarray(X, dtype=float), pred_contrib=True)


class MonoCat(CatBoostRegressor):
    """Ангиллын хувьсагчтай шууд ажилладаг, monotonic CatBoost.

    CatBoost monotone_constraints-тай үед бүх таамаглалыг тогтмол доогуур гаргадаг (энэ өгөгдөлд log үнээр −0.18,
    өөрөөр хэлбэл ~16% хямд; хязгаарлалтгүй үед 0). Сургалтын дундаж үлдэгдлийг загварын суурь утгад (bias) нэмнэ.
    Тогтмол тоо нэмэх нь monotonic чанарыг өөрчлөхгүй."""

    @staticmethod
    def _prep(X):
        X = X.copy()
        for c in X.columns:
            if not is_numeric_dtype(X[c]):
                X[c] = X[c].astype(str)
        return X

    def _cats(self, X):
        return [i for i, c in enumerate(X.columns) if not is_numeric_dtype(X[c])]

    def fit(self, X, y, **kw):
        X = self._prep(X)
        self.columns_ = list(X.columns)
        # Параметрийг set_params-аар өөрчилбөл sklearn clone эвдэрдэг тул түр солиод сэргээнэ
        saved = self._init_params.get("monotone_constraints")
        self._init_params["monotone_constraints"] = [mono_of(c) for c in X.columns]
        try:
            super().fit(X, y, cat_features=self._cats(X), **kw)
            scale, bias = self.get_scale_and_bias()
            self.set_scale_and_bias(scale, bias + float(np.mean(np.asarray(y) - super().predict(X))))
            return self
        finally:
            if saved is None:
                self._init_params.pop("monotone_constraints", None)
            else:
                self._init_params["monotone_constraints"] = saved

    def predict(self, X, **kw):
        return super().predict(self._prep(X), **kw)

    def contributions(self, X):
        X = self._prep(X)
        return self.get_feature_importance(Pool(X, cat_features=self._cats(X)), type="ShapValues")


def pipe(model, cat=False):
    return Pipeline([("pre", make_cat_preprocessor() if cat else make_preprocessor()), ("model", model)])


def default_xgb(seed=42, **kw):
    p = dict(n_estimators=800, learning_rate=0.03, max_depth=5, subsample=0.8, colsample_bytree=0.8,
             random_state=seed, n_jobs=1)
    return MonoXGB(**{**p, **kw})


def default_lgbm(seed=42, **kw):
    p = dict(n_estimators=800, learning_rate=0.03, num_leaves=15, min_child_samples=5, subsample=0.8,
             subsample_freq=1, colsample_bytree=0.8, random_state=seed, verbose=-1, n_jobs=1)
    return MonoLGBM(**{**p, **kw})


def default_cat(seed=42, **kw):
    p = dict(iterations=1000, learning_rate=0.05, depth=6, random_seed=seed, verbose=0, thread_count=1, allow_writing_files=False)
    return MonoCat(**{**p, **kw})


# ---------------------------------------------------------------- Үнэлгээ
def _mape_exp(y, p):
    return 100 * mean_absolute_percentage_error(np.exp(y), np.exp(p))


SCORING = {"r2": "r2", "mape": make_scorer(_mape_exp, greater_is_better=False)}


def repeated_cv(estimator, X, y, n_splits=5, n_repeats=3, seed=42):
    """Repeated K-Fold: 5 хуваалт × 3 давталт = 15 үнэлгээ → дундаж ± стандарт хазайлт."""
    cv = RepeatedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=seed)
    s = cross_validate(estimator, X, y, cv=cv, scoring=SCORING, n_jobs=-1)
    return {"CV R²": s["test_r2"].mean(), "CV R² ±": s["test_r2"].std(),
            "CV MAPE %": -s["test_mape"].mean(), "CV MAPE ±": s["test_mape"].std()}


def monotonic_violation_rate(model, X, step_km=20_000):
    """Гүйлтийг step_km-ээр нэмэхэд үнэ ӨССӨН машинуудын хувь (0 байх ёстой)."""
    X2 = X.copy()
    km = np.expm1(X2["log_mileage"].fillna(X2["log_mileage"].median()))
    X2["log_mileage"] = np.log1p(km + step_km)
    X1 = X.copy()
    X1["log_mileage"] = np.log1p(km)
    return float((model.predict(X2) > model.predict(X1) + 1e-9).mean())


# ---------------------------------------------------------------- Conformal
def fit_conformal(pred_log, y_log, alpha=0.2, n_bins=4):
    """Mondrian (сегментчилсэн) split-conformal: out-of-fold үлдэгдлээс таамагласан
    үнийн сегмент бүрт тусдаа интервалын хязгаар тооцно. alpha=0.2 → 80% интервал."""
    pred_log, y_log = np.asarray(pred_log), np.asarray(y_log)
    edges = np.quantile(pred_log, np.linspace(0, 1, n_bins + 1))
    edges[0], edges[-1] = -np.inf, np.inf
    lo, hi = [], []
    for i in range(n_bins):
        m = (pred_log >= edges[i]) & (pred_log < edges[i + 1])
        r = np.sort(y_log[m] - pred_log[m])
        n = len(r)
        k_lo = max(int(np.floor((n + 1) * alpha / 2)) - 1, 0)
        k_hi = min(int(np.ceil((n + 1) * (1 - alpha / 2))) - 1, n - 1)
        lo.append(float(r[k_lo])); hi.append(float(r[k_hi]))
    return {"edges": edges.tolist(), "lo": lo, "hi": hi, "alpha": alpha}


def conformal_interval(pred_log, conf):
    pred_log = np.atleast_1d(pred_log)
    idx = np.clip(np.searchsorted(conf["edges"], pred_log, side="right") - 1, 0, len(conf["lo"]) - 1)
    return np.exp(pred_log + np.array(conf["lo"])[idx]), np.exp(pred_log + np.array(conf["hi"])[idx])


# ---------------------------------------------------------------- SHAP
def _pipe_shap(p, X):
    Xt = p[:-1].transform(X)
    c = p[-1].contributions(Xt)
    vals = pd.DataFrame(c[:, :-1], columns=Xt.columns, index=X.index)
    agg = vals.T.groupby([original_feature(col) for col in vals.columns]).sum().T
    return agg.reindex(columns=FEATURES, fill_value=0.0), c[:, -1]


def shap_values(model, X):
    """log(үнэ)-ийн SHAP утга, эх шинж чанараар нэгтгэсэн.
    Voting ансамбль бол загвар бүрийн SHAP-ийн дундаж (дундажлал шугаман тул яг тэнцүү).
    Буцаах: (DataFrame n×features, base_values массив)."""
    pipes = model.estimators_ if isinstance(model, VotingRegressor) else [model]
    parts = [_pipe_shap(p, X) for p in pipes]
    vals = sum(v for v, _ in parts) / len(parts)
    base = sum(b for _, b in parts) / len(parts)
    return vals, base
