import json
import os
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.metrics import precision_recall_curve

# Project layout: data/ (input), models/ and results/ (outputs), next to this notebooks/ folder.
# Set AMR_DATA_DIR to read clean_full.csv from somewhere else.
ROOT = Path(__file__).resolve().parent.parent
RAW = Path(os.environ.get("AMR_DATA_DIR", ROOT / "data"))
DATA_FILE = "clean_full.csv"
INFO_FILE = "clean_info.json"
RESULTS = ROOT / "results"
MODELS = ROOT / "models"
RANDOM_SPLIT = ROOT / "archive" / "random_split"   # the team's original random-split run, kept for comparison
RESULTS.mkdir(exist_ok=True)

CAT = ["ordering_mode", "culture_description"]
CONTINUOUS = ["age_num", "nursing_home_visit_culture", "prior_abx_n", "prior_abx_min_time", "proc_min_time",
              "prior_org_min_days", "past_R_n", "adi_score"]
CONFIGS = [("empirical", False), ("organism", False), ("empirical", True), ("organism", True)]

# Temporal split: train on older years, tune on the middle, test on the newest years.
TRAIN_UNTIL, VAL_UNTIL = 2019, 2021

SAMPLE_TYPES = ["URINE", "BLOOD", "RESPIRATORY"]
GENDER_LABELS = {1: "Male", 0: "Female"}  # confirmed by the team: man = 1, woman = 0

# WHO AWaRe groups (Access / Watch / Reserve) for the 28 targets. Check against the current WHO list.
AWARE = {
    "Amikacin": "Access", "Amoxicillin/Clavulanic Acid": "Access", "Ampicillin": "Access",
    "Ampicillin/Sulbactam": "Access", "Cefazolin": "Access", "Clindamycin": "Access", "Gentamicin": "Access",
    "Nitrofurantoin": "Access", "Oxacillin": "Access", "Penicillin": "Access", "Tetracycline": "Access",
    "Trimethoprim/Sulfamethoxazole": "Access",
    "Cefepime": "Watch", "Cefoxitin": "Watch", "Ceftazidime": "Watch", "Ceftriaxone": "Watch",
    "Ciprofloxacin": "Watch", "Ertapenem": "Watch", "Erythromycin": "Watch", "Imipenem": "Watch",
    "Levofloxacin": "Watch", "Meropenem": "Watch", "Moxifloxacin": "Watch", "Piperacillin/Tazobactam": "Watch",
    "Tobramycin": "Watch", "Vancomycin": "Watch",
    "Aztreonam": "Reserve", "Linezolid": "Reserve",
}

# Clinically sensible single-drug options per sample type, ordered narrow -> broad.
# A drug only stays in the final ladder if it also passes the data rules in eligible_ladder().
CLINICAL_LADDER = {
    "URINE": ["Nitrofurantoin", "Trimethoprim/Sulfamethoxazole", "Cefazolin", "Amoxicillin/Clavulanic Acid",
              "Gentamicin", "Ciprofloxacin", "Levofloxacin", "Ceftriaxone", "Piperacillin/Tazobactam",
              "Ertapenem", "Meropenem"],
    "BLOOD": ["Ceftriaxone", "Piperacillin/Tazobactam", "Cefepime", "Meropenem"],
    "RESPIRATORY": ["Levofloxacin", "Cefepime", "Piperacillin/Tazobactam", "Meropenem"],
}
MIN_TESTED_SHARE = 0.35   # lab must test the drug on >= 35% of cultures of that sample type
MIN_VAL_AUROC = 0.65      # the drug's model must reach this AUROC on validation


def temporal_split(df, train_until=TRAIN_UNTIL, val_until=VAL_UNTIL):
    df = df.copy()
    df["split_random"] = df["split"]
    df["split"] = np.select([df.year <= train_until, df.year <= val_until], ["train", "val"], default="test")
    return df


def load(split="temporal"):
    """split='temporal' (default, used for all final results) or 'random' (the team's original split)."""
    df = pd.read_csv(RAW / DATA_FILE, low_memory=False)
    info = json.load(open(RAW / INFO_FILE))
    df["lab_median_hgb"] = df["lab_median_hgb"] / 1000
    info["fill"]["lab_median_hgb"] = info["fill"]["lab_median_hgb"] / 1000
    if split == "temporal":
        df = temporal_split(df)
    return df, info


def recommend(p_works, ladder, threshold=0.80):
    """p_works: dict antibiotic -> calibrated probability that the drug works (1 - P(resistant)).
    Returns the first (narrowest) drug on the ladder that reaches the threshold, or None."""
    for ab in ladder:
        if p_works.get(ab, 0.0) >= threshold:
            return ab
    return None


def eligible_ladder(df, sample_type, val_auroc):
    """Narrow-to-broad candidate list for one sample type after the data rules.
    val_auroc: dict antibiotic -> validation AUROC of the chosen model."""
    g = df[(df.split == "train") & (df.culture_description == sample_type)]
    keep = []
    for ab in CLINICAL_LADDER[sample_type]:
        share = g[ab].notna().mean()
        if share >= MIN_TESTED_SHARE and val_auroc.get(ab, 0) >= MIN_VAL_AUROC:
            keep.append(ab)
    return keep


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