"""Builds the figures used in docs/AMR_Project_Guide.pdf. Run with the project .venv."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import pandas as pd
from sklearn.metrics import roc_curve, roc_auc_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "notebooks"))
from common import load, RESULTS  # noqa: E402

OUT = ROOT / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GOOD, BAD = "#0aac23", "#dc3c3d"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
    "axes.edgecolor": "#cccccc", "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.axisbelow": True, "savefig.dpi": 200, "savefig.bbox": "tight",
})

per = pd.read_csv(ROOT / "docs" / "per_antibiotic.csv", index_col=0)
# Beginner-guide snapshot only: one real test culture scored by the FIRST models (logistic regression, random
# split, uncalibrated). Not current results: the final models and the dashboard give different numbers.
example = pd.read_csv(ROOT / "docs" / "guide_example_patient_logreg_random_split.csv")


def pipeline():
    fig, ax = plt.subplots(figsize=(10, 2.6))
    ax.axis("off"); ax.set_xlim(0, 103); ax.set_ylim(0, 30)
    boxes = [
        ("1. Patient info", "age, sex, ward,\npast antibiotics,\npast cultures", True),
        ("2. Preprocessing", "fill missing values,\none-hot encode text,\nscale numbers", True),
        ("3. 28 models", "one classifier per\nantibiotic\n(LogReg / Tree)", True),
        ("4. Probabilities", "P(resistant) for each\nantibiotic, e.g.\nCipro 0.42", True),
        ("5. Recommend", "narrowest drug with\nP(works) >= 80%,\n+ SHAP reason", False),
        ("6. Dashboard", "doctor fills a form,\nsees the ranked list\n(Streamlit)", False),
    ]
    w, gap = 14.5, 2.6
    for i, (title, body, built) in enumerate(boxes):
        x = 1 + i * (w + gap)
        ax.add_patch(FancyBboxPatch((x, 3), w, 24, boxstyle="round,pad=0.4,rounding_size=1.2",
                                    fc="#eaf3fd" if built else "white", ec=BLUE if built else "#999999",
                                    lw=1.4, ls="-" if built else (0, (4, 3))))
        ax.text(x + w / 2, 22.5, title, ha="center", va="center", fontsize=9, weight="bold")
        ax.text(x + w / 2, 11.5, body, ha="center", va="center", fontsize=7.6, color=INK2)
        if i < len(boxes) - 1:
            ax.annotate("", xy=(x + w + gap - 0.2, 15), xytext=(x + w + 0.6, 15),
                        arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.2))
    ax.text(1, 0.2, "Solid boxes: built by the team.   Dashed boxes: still to build.", fontsize=8, color=INK2)
    fig.savefig(OUT / "pipeline.png"); plt.close(fig)


def resistance():
    d = per.sort_values("resistant_pct")
    fig, ax = plt.subplots(figsize=(7.5, 6.6))
    ax.barh(d.index, d.resistant_pct, color=BLUE, height=0.7)
    for y, v in enumerate(d.resistant_pct):
        ax.text(v + 0.6, y, f"{v:.1f}%", va="center", fontsize=7.5, color=INK2)
    ax.set_xlabel("% of tested cultures that were RESISTANT")
    ax.set_xlim(0, 60); ax.grid(axis="y", visible=False); ax.tick_params(axis="y", labelsize=8)
    fig.savefig(OUT / "resistance.png"); plt.close(fig)


def auroc():
    d = per.sort_values("empirical")
    fig, ax = plt.subplots(figsize=(7.5, 6.8))
    y = range(len(d))
    ax.hlines(y, d.empirical, d.organism, color="#bbbbbb", lw=1.5)
    ax.scatter(d.empirical, y, color=BLUE, s=36, zorder=3, label="empirical (organism unknown)")
    ax.scatter(d.organism, y, color=ORANGE, s=36, zorder=3, label="organism known")
    ax.axvline(0.5, color=INK2, lw=1, ls=":")
    ax.text(0.505, len(d) - 0.6, "0.5 = coin flip", fontsize=7.5, color=INK2)
    ax.set_yticks(list(y)); ax.set_yticklabels(d.index, fontsize=8)
    ax.set_xlim(0.48, 1.0); ax.set_xlabel("Test AUROC (Logistic Regression)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    fig.savefig(OUT / "auroc.png"); plt.close(fig)


def split_by_year(df):
    ct = pd.crosstab(df.year, df.split)[["train", "val", "test"]]
    ct = ct.loc[2008:2023]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.3), sharey=True)
    bottom = 0
    for col, c in zip(["train", "val", "test"], [BLUE, ORANGE, AQUA]):
        axes[0].bar(ct.index, ct[col], bottom=bottom, color=c, label=col, width=0.8, edgecolor="white", lw=1)
        bottom = bottom + ct[col]
    axes[0].set_title("NOW: random split by patient\n(every year is in train, val and test)", fontsize=9)
    axes[0].legend(frameon=False, fontsize=8, loc="upper left")
    tot = ct.sum(axis=1)
    colors = [BLUE if yr <= 2019 else ORANGE if yr <= 2021 else AQUA for yr in tot.index]
    axes[1].bar(tot.index, tot, color=colors, width=0.8)
    from matplotlib.patches import Patch
    axes[1].legend(handles=[Patch(color=BLUE, label="train"), Patch(color=ORANGE, label="val"), Patch(color=AQUA, label="test")], frameon=False, fontsize=8, loc="upper left")
    axes[1].set_title("PROPOSED: temporal split\ntrain <= 2019, val 2020-21, test 2022-24", fontsize=9)
    for a in axes:
        a.set_xticks(range(2008, 2024, 3)); a.grid(axis="x", visible=False)
    axes[0].set_ylabel("number of cultures")
    fig.tight_layout(); fig.savefig(OUT / "split.png"); plt.close(fig)


def example_patient():
    d = example.sort_values("p_works")
    fig, ax = plt.subplots(figsize=(7.5, 6.6))
    ax.barh(d.antibiotic, d.p_works * 100, color=BLUE, height=0.7)
    ax.axvline(80, color=INK2, ls="--", lw=1)
    ax.text(80.8, len(d) - 0.4, "80% cut-off", fontsize=7.5, color=INK2)
    for y, (p, lab) in enumerate(zip(d.p_works, d.lab_result)):
        ax.text(p * 100 + 1, y, f"{p*100:.0f}%", va="center", fontsize=7.5, color=INK2)
        if lab == lab:  # not NaN
            txt, col = ("lab: RESISTANT", BAD) if lab == 1 else ("lab: susceptible", GOOD)
            ax.text(103, y, txt, va="center", fontsize=7.5, color=col, weight="bold")
    ax.set_xlim(0, 130); ax.set_xticks(range(0, 101, 20))
    ax.set_xlabel("model's P(antibiotic works) = 1 - P(resistant)")
    ax.grid(axis="y", visible=False); ax.tick_params(axis="y", labelsize=8)
    fig.savefig(OUT / "example.png"); plt.close(fig)


def roc():
    probs = pd.read_csv(RESULTS / "logreg_probs.csv")
    g = probs[(probs.split == "test") & (probs.antibiotic == "Ciprofloxacin")]
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    for mode, c in [("empirical", BLUE), ("organism", ORANGE)]:
        s = g[g["mode"] == mode]
        fpr, tpr, _ = roc_curve(s.y_true, s.p_resistant)
        ax.plot(fpr, tpr, color=c, lw=2, label=f"{mode}  AUROC = {roc_auc_score(s.y_true, s.p_resistant):.2f}")
    ax.plot([0, 1], [0, 1], color=INK2, ls=":", lw=1, label="random guess  AUROC = 0.50")
    ax.set_xlabel("false alarm rate (susceptible called resistant)")
    ax.set_ylabel("catch rate (resistant correctly flagged)")
    ax.set_title("ROC curve, Ciprofloxacin (test set)", fontsize=9)
    ax.legend(frameon=False, fontsize=7.5, loc="lower right")
    fig.savefig(OUT / "roc.png"); plt.close(fig)


if __name__ == "__main__":
    df, _ = load()
    pipeline(); resistance(); auroc(); split_by_year(df); example_patient(); roc()
    print("figures written to", OUT)
