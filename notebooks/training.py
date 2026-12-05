"""Shared training loop: one model per antibiotic, best settings chosen on validation AUROC."""
import itertools

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import Pipeline

from common import MODELS, RESULTS, build_preprocessor, collect_probs, get_features, get_xy, safe, save_probs

RUN = [("empirical", True), ("organism", True)]


def feature_weights(model, names):
    if hasattr(model, "feature_importances_"):
        return pd.Series(model.feature_importances_, index=names)
    return pd.Series(model.coef_[0], index=names)


def train_all(df, info, model_name, make_model, grid, scale, run=RUN, log=print):
    """make_model(params, ytr) -> unfitted estimator. grid: dict of lists."""
    frames, params, tops = [], [], []
    keys = list(grid)
    for mode, vitals_labs in run:
        fset = "extended" if vitals_labs else "core"
        feats = get_features(info, mode, vitals_labs)
        (MODELS / model_name / mode).mkdir(parents=True, exist_ok=True)
        for ab in info["targets"]:
            Xtr, ytr = get_xy(df, ab, "train", feats)
            Xva, yva = get_xy(df, ab, "val", feats)
            prep = build_preprocessor(feats, scale=scale).fit(Xtr)
            Ptr, Pva = prep.transform(Xtr), prep.transform(Xva)
            best = None
            for values in itertools.product(*grid.values()):
                p = dict(zip(keys, values))
                m = make_model(p, ytr).fit(Ptr, ytr)
                auc = roc_auc_score(yva, m.predict_proba(Pva)[:, 1])
                if best is None or auc > best[0]:
                    best = (auc, p, m)
            val_auc, p, m = best
            pipe = Pipeline([("prep", prep), ("model", m)])
            frames.append(collect_probs(df, pipe, model_name, mode, fset, ab, feats))
            params.append({"model": model_name, "mode": mode, "features": fset, "antibiotic": ab, **p,
                           "val_auroc": round(val_auc, 4), "n_train": len(ytr)})
            joblib.dump(pipe, MODELS / model_name / mode / f"{safe(ab)}.joblib", compress=3)
            names = [n.split("__", 1)[1] for n in prep.get_feature_names_out()]
            w = feature_weights(m, names)
            top = w.reindex(w.abs().sort_values(ascending=False).index).head(5)
            for rank, (feat, val) in enumerate(top.items(), 1):
                tops.append({"model": model_name, "mode": mode, "antibiotic": ab, "rank": rank,
                             "feature": feat, "weight": round(float(val), 4)})
        log(f"done: {model_name} {mode}")
    probs = save_probs(frames, model_name)
    pd.DataFrame(params).to_csv(RESULTS / f"{model_name}_params.csv", index=False)
    pd.DataFrame(tops).to_csv(RESULTS / f"{model_name}_top_features.csv", index=False)
    test = probs[probs.split == "test"]
    check = (test.groupby(["mode", "antibiotic"])
             .apply(lambda g: roc_auc_score(g.y_true, g.p_resistant), include_groups=False)
             .groupby("mode").mean().round(3))
    log("mean test AUROC:\n" + check.to_string())
    return probs


def balance_weight(y):
    y = np.asarray(y)
    return (y == 0).sum() / max((y == 1).sum(), 1)
