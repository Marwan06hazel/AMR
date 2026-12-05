"""Copies the final models and the small tables the dashboard needs into app/assets.
Run after notebooks/Recommendation.ipynb:  python app/build_assets.py"""
import json
import shutil
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "notebooks"))
from common import AWARE, MODELS, RESULTS, get_features, get_xy, load, safe  # noqa: E402

ASSETS = HERE / "assets"
(ASSETS / "models").mkdir(parents=True, exist_ok=True)

df, info = load()
feats = get_features(info, "empirical", True)
final = pd.read_csv(RESULTS / "final_models.csv")

lr_means = {}
for ab in final.antibiotic:
    src = MODELS / "final" / f"{safe(ab)}.joblib"
    shutil.copy(src, ASSETS / "models" / src.name)
    pipe = joblib.load(src).estimator.estimator
    if hasattr(pipe.named_steps["model"], "coef_"):
        Xtr, _ = get_xy(df, ab, "train", feats)
        lr_means[ab] = pipe.named_steps["prep"].transform(Xtr.sample(2000, random_state=0)).mean(0).tolist()

# typical "days since" when the event happened but the user does not know the date
typical_days = {c: float(df.loc[df[c] != info["fill"][c], c].median())
                for c in ["prior_abx_min_time", "proc_min_time", "prior_org_min_days"]}

meta = {
    "features": feats,
    "typical_days": typical_days,
    "fill": info["fill"],
    "age_map": info["age_map"],
    "targets": info["targets"],
    "aware": AWARE,
    "ladders": json.load(open(RESULTS / "ladders.json"))["ladders"],
    "lr_means": lr_means,
    "test_years": "2022-2024",
}
json.dump(meta, open(ASSETS / "meta.json", "w"))
final.to_csv(ASSETS / "final_models.csv", index=False)
for name in ["recommendation_results.csv"]:
    shutil.copy(RESULTS / name, ASSETS / name)

# resistance statistics per year, sample type and antibiotic (aggregates only, no patient rows)
rows = []
for (yr, st), g in df.groupby(["year", "culture_description"]):
    for ab in info["targets"]:
        s = g[ab].dropna()
        if len(s) >= 100:
            rows.append({"year": yr, "sample": st, "antibiotic": ab, "tested": len(s),
                         "resistant_pct": round(100 * s.mean(), 1)})
pd.DataFrame(rows).to_csv(ASSETS / "resistance_by_year.csv", index=False)
size = sum(f.stat().st_size for f in ASSETS.rglob("*") if f.is_file()) / 1e6
print(f"assets written to {ASSETS} ({size:.1f} MB)")
