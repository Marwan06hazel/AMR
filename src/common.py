import json
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.metrics import precision_recall_curve

RAW = Path(r"C:\Users\k\Desktop\DEPI GP\AMR Dataset")
DATA_FILE = "clean_full.csv"
INFO_FILE = "clean_info.json"
RESULTS = RAW / "results"
MODELS = RAW / "models"
RESULTS.mkdir(exist_ok=True)

CAT = ["ordering_mode", "culture_description"]
CONTINUOUS = ["age_num", "nursing_home_visit_culture", "prior_abx_n", "prior_abx_min_time", "proc_min_time",
              "prior_org_min_days", "past_R_n", "adi_score"]
CONFIGS = [("empirical", False), ("organism", False), ("empirical", True), ("organism", True)]


def load():
    df = pd.read_csv(RAW / DATA_FILE, low_memory=False)
    info = json.load(open(RAW / INFO_FILE))
    df["lab_median_hgb"] = df["lab_median_hgb"] / 1000
    info["fill"]["lab_median_hgb"] = info["fill"]["lab_median_hgb"] / 1000
    return df, info


def get_features(info, mode="empirical", vitals_labs=False):
    feats = list(info["features_empirical"])
    if not vitals_labs:
        feats = [c for c in feats if c not in info["vitals_labs"]]
    if mode == "organism":
        feats.append("organism")
    return feats


def get_xy(df, antibiotic, split, feats):
    rows = df[(df.split == split) & df[antibiotic].notna()]
    return rows[feats], rows[antibiotic].astype(int)


def build_preprocessor(feats, scale=True):
    cats = [c for c in feats if c in CAT or c == "organism"]
    nums = [c for c in feats if c in CONTINUOUS or c.startswith(("vit_", "lab_"))]
    rest = [c for c in feats if c not in cats + nums]
    steps = [("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cats)]
    if nums:
        steps.append(("num", StandardScaler() if scale else "passthrough", nums))
    steps.append(("bin", "passthrough", rest))
    return ColumnTransformer(steps)


def safe(name):
    return name.replace("/", "_").replace(" ", "_")


def best_threshold(y, p):
    prec, rec, thr = precision_recall_curve(y, p)
    f1 = 2 * prec[:-1] * rec[:-1] / np.clip(prec[:-1] + rec[:-1], 1e-9, None)
    return float(thr[np.argmax(f1)])


def collect_probs(df, pipe, model_name, mode, fset, antibiotic, feats):
    parts = []
    for split in ["val", "test"]:
        X, y = get_xy(df, antibiotic, split, feats)
        parts.append(pd.DataFrame({
            "model": model_name, "mode": mode, "features": fset, "antibiotic": antibiotic, "split": split,
            "order_proc_id_coded": df.loc[X.index, "order_proc_id_coded"].values,
            "y_true": y.values, "p_resistant": pipe.predict_proba(X)[:, 1].round(5)}))
    return pd.concat(parts, ignore_index=True)


def save_probs(frames, model_name):
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(RESULTS / f"{model_name}_probs.csv", index=False)
    return out