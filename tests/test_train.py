import json

import numpy as np

from preprocess import FEATURES, add_features, clean, load_raw
from train import ROOT, build_ensemble


def test_ensemble_trains_on_small_sample():
    df = clean(load_raw(ROOT / "data" / "unegui_cars.xlsx")).sample(200, random_state=0)
    params = json.loads((ROOT / "models" / "metrics.json").read_text(encoding="utf-8"))["best_params"]
    params = {k: {**v, **({"n_estimators": 50} if "n_estimators" in v else {"iterations": 50})} for k, v in params.items()}
    X = add_features(df)[FEATURES]
    m = build_ensemble(params).fit(X, np.log(df.price.values))
    assert np.isfinite(m.predict(X)).all()
