"""Tables and figures for the final report and slides. Run after all notebooks."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "notebooks"))
from common import RESULTS, RANDOM_SPLIT  # noqa: E402

OUT = ROOT / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
BLUE, ORANGE, AQUA, GRAY = "#257de0", "#f47230", "#00b894", "#9a9a9a"
INK2 = "#666666"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6",
                     "axes.axisbelow": True, "axes.edgecolor": "#cccccc", "xtick.color": INK2,
                     "ytick.color": INK2, "axes.labelcolor": INK2, "savefig.dpi": 200, "savefig.bbox": "tight"})
NAMES = {"logreg": "Logistic Regression", "tree": "Decision Tree", "rf": "Random Forest", "xgb": "XGBoost",
         "lgbm": "LightGBM"}


def per_ab_scores(path):
    p = pd.read_csv(path)
    t = p[p.split == "test"]
    return (t.groupby(["model", "mode", "antibiotic"])
            .apply(lambda g: pd.Series({"auroc": roc_auc_score(g.y_true, g.p_resistant),
                                        "pr_auc": average_precision_score(g.y_true, g.p_resistant)}),
                   include_groups=False).reset_index())


def main():
    temporal = pd.concat([per_ab_scores(f) for f in RESULTS.glob("*_probs.csv")], ignore_index=True)
    temporal["split"] = "temporal"
    rnd_dir = RANDOM_SPLIT / "results"
    rnd = pd.concat([per_ab_scores(f) for f in rnd_dir.glob("*_probs.csv")], ignore_index=True)
    rnd["split"] = "random"
    both = pd.concat([temporal, rnd], ignore_index=True)
    both.to_csv(OUT.parent / "per_antibiotic_scores.csv", index=False)

    comp = (temporal.groupby(["model", "mode"])[["auroc", "pr_auc"]].mean().round(3).unstack("mode"))
    comp.columns = [f"{m}_{mode}" for m, mode in comp.columns]
    comp = comp.reindex([m for m in NAMES if m in comp.index])
    comp.index = [NAMES[m] for m in comp.index]
    comp.to_csv(OUT.parent / "model_comparison.csv")
    print(comp)

    rv = (both[both.model == "logreg"].groupby(["model", "mode", "split"]).auroc.mean().round(3)
          .unstack("split"))
    rv.to_csv(OUT.parent / "random_vs_temporal.csv")
    print(rv)

    # wins per antibiotic (empirical, by validation AUROC)
    params = pd.concat([pd.read_csv(f) for f in RESULTS.glob("*_params.csv")], ignore_index=True)
    emp = params[params["mode"] == "empirical"]
    wins = emp.loc[emp.groupby("antibiotic").val_auroc.idxmax()].model.map(NAMES).value_counts()
    wins.to_csv(OUT.parent / "model_wins.csv")
    print(wins)

    # figure: model comparison
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
    y = range(len(comp))
    for ax, metric, title in [(axes[0], "auroc", "Mean test AUROC"), (axes[1], "pr_auc", "Mean test PR-AUC")]:
        ax.barh([i + 0.2 for i in y], comp[f"{metric}_empirical"], height=0.38, color=BLUE,
                label="empirical (organism unknown)")
        ax.barh([i - 0.2 for i in y], comp[f"{metric}_organism"], height=0.38, color=ORANGE,
                label="organism known (upper bound)")
        for i, (a, b) in enumerate(zip(comp[f"{metric}_empirical"], comp[f"{metric}_organism"])):
            ax.text(a + 0.005, i + 0.2, f"{a:.3f}", va="center", fontsize=7.5, color=INK2)
            ax.text(b + 0.005, i - 0.2, f"{b:.3f}", va="center", fontsize=7.5, color=INK2)
        ax.set_title(title, fontsize=9.5)
        ax.set_xlim(0.3 if metric == "pr_auc" else 0.5, 0.95 if metric == "auroc" else 0.75)
        ax.grid(axis="y", visible=False)
    axes[0].set_yticks(list(y)); axes[0].set_yticklabels(comp.index)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, fontsize=8, frameon=False, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.06))
    fig.savefig(OUT / "model_comparison.png"); plt.close(fig)

    recommendation_chart()
    pipeline_final()

    # figure: random vs temporal (logreg, empirical) per antibiotic
    lr = both[(both.model == "logreg") & (both["mode"] == "empirical")].pivot(index="antibiotic", columns="split",
                                                                             values="auroc").sort_values("temporal")
    fig, ax = plt.subplots(figsize=(7.5, 6.6))
    yy = range(len(lr))
    ax.hlines(yy, lr.random, lr.temporal, color="#bbbbbb", lw=1.5)
    ax.scatter(lr.random, yy, color=GRAY, s=30, zorder=3, label="random split (team's original)")
    ax.scatter(lr.temporal, yy, color=BLUE, s=30, zorder=3, label="temporal split (test 2022-2024)")
    ax.set_yticks(list(yy)); ax.set_yticklabels(lr.index, fontsize=8)
    ax.set_xlabel("Test AUROC, Logistic Regression, empirical"); ax.grid(axis="y", visible=False)
    ax.legend(fontsize=7.5, frameon=False, loc="lower right")
    fig.savefig(OUT / "random_vs_temporal.png"); plt.close(fig)

    # figure: final model per antibiotic
    final = pd.read_csv(RESULTS / "final_models.csv").sort_values("test_auroc")
    colors = {"Access": AQUA, "Watch": ORANGE, "Reserve": "#ec4647"}
    fig, ax = plt.subplots(figsize=(7.5, 6.6))
    ax.barh(final.antibiotic, final.test_auroc, color=[colors[a] for a in final.aware], height=0.7)
    for i, (v, m) in enumerate(zip(final.test_auroc, final.model)):
        ax.text(v + 0.004, i, f"{v:.3f}  {NAMES[m]}", va="center", fontsize=7, color=INK2)
    ax.set_xlim(0.5, 1.05); ax.set_xlabel("Test AUROC (2022-2024), final calibrated model")
    ax.grid(axis="y", visible=False); ax.tick_params(axis="y", labelsize=8)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=f"WHO {k}") for k, c in colors.items()], fontsize=7.5,
              frameon=False, loc="lower right")
    fig.savefig(OUT / "final_models.png"); plt.close(fig)
    print("figures written to", OUT)


def recommendation_chart():
    rec = pd.read_csv(RESULTS / "recommendation_results.csv")
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), gridspec_kw={"width_ratios": [8, 7, 8]})
    for ax, st in zip(axes, ["URINE", "BLOOD", "RESPIRATORY"]):
        r = rec[rec["sample"] == st].iloc[::-1]
        model = r.strategy.str.startswith("model")
        labels = r.strategy.str.replace("model + ladder, threshold ", "model, ", regex=False) \
                           .str.replace("always ", "always ", regex=False) \
                           .str.replace("Trimethoprim/Sulfamethoxazole", "TMP/SMX") \
                           .str.replace("Piperacillin/Tazobactam", "Pip/Tazo")
        ax.barh(labels, r["success_%"], color=[BLUE if m else GRAY for m in model], height=0.65)
        for i, (s, a) in enumerate(zip(r["success_%"], r["access_%"])):
            ax.text(s + 0.4, i, f"{s:.1f}%   Access {a:.0f}%", va="center", fontsize=7, color=INK2)
        ax.set_xlim(60, 112); ax.set_title(st, fontsize=10); ax.grid(axis="y", visible=False)
        ax.set_xlabel("% recommended drug worked (lab)"); ax.tick_params(axis="y", labelsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "recommendation_results.png"); plt.close(fig)


def pipeline_final():
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(10, 2.5))
    ax.axis("off"); ax.set_xlim(0, 103); ax.set_ylim(0, 30); ax.grid(False)
    boxes = [("1. Patient info", "known before the\nculture order:\nhistory, ward, age"),
             ("2. Preprocess", "one-hot, scaling,\nfill missing"),
             ("3. 28 models", "best of LR, DT, RF,\nXGBoost, LightGBM\n(validation AUROC)"),
             ("4. Calibrate", "isotonic on\n2020-2021"),
             ("5. Recommend", "narrow to broad\n(WHO AWaRe),\nfirst >= 80/85/90%"),
             ("6. Dashboard", "Streamlit,\nSHAP reasons")]
    w, gap = 14.5, 2.6
    for i, (title, body) in enumerate(boxes):
        x = 1 + i * (w + gap)
        ax.add_patch(FancyBboxPatch((x, 3), w, 24, boxstyle="round,pad=0.4,rounding_size=1.2", fc="#eaf3fd",
                                    ec=BLUE, lw=1.4))
        ax.text(x + w / 2, 22.5, title, ha="center", va="center", fontsize=8.8, weight="bold", color="#191919")
        ax.text(x + w / 2, 11.5, body, ha="center", va="center", fontsize=7.4, color=INK2)
        if i < len(boxes) - 1:
            ax.annotate("", xy=(x + w + gap - 0.2, 15), xytext=(x + w + 0.6, 15),
                        arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.2))
    fig.savefig(OUT / "pipeline_final.png"); plt.close(fig)


if __name__ == "__main__":
    main()
