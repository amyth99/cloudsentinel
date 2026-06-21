r"""
make_figures.py - Week 7, Phase 6

Produces five PNG figures for Chapter 5 from the CSVs already produced
in Phases 2-5. matplotlib only (no seaborn dependency).

Inputs expected in the current directory:
    metrics_overall.csv     (Phase 2)
    metrics_by_type.csv     (Phase 3)
    sample_shap.csv         (Phase 4, scored)
    sample_llm.csv          (Phase 5, scored)

Outputs (in ./figures/):
    fig_f1_by_detector.png
    fig_recall_heatmap.png
    fig_confusion_ensemble.png
    fig_shap_distribution.png
    fig_llm_scores.png

Usage (PowerShell):
    python make_figures.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Style tokens
# ---------------------------------------------------------------------------
NAVY = "#21295C"
DEEP = "#065A82"
TEAL = "#1C7293"
ICE = "#CADCFC"
GREY = "#6B7280"
RED = "#B33951"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 11,
    "axes.edgecolor": GREY,
    "axes.linewidth": 0.8,
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})

FIG_DIR = Path("figures")
FIG_DIR.mkdir(exist_ok=True)


def require(path: str) -> Path:
    p = Path(path)
    if not p.exists():
        print(f"ERROR: required input not found: {p}", file=sys.stderr)
        print("       Run the earlier phase scripts first.", file=sys.stderr)
        sys.exit(1)
    return p


# ---------------------------------------------------------------------------
# Figure 1: F1 by detector (headline figure)
# ---------------------------------------------------------------------------
def fig1_f1_by_detector():
    df = pd.read_csv(require("metrics_overall.csv"))
    df = df.set_index("detector").reindex(["Z-score", "IQR", "Isolation Forest", "Ensemble"])

    fig, ax = plt.subplots(figsize=(7, 5))
    colors = [TEAL, DEEP, GREY, NAVY]
    bars = ax.bar(df.index, df["f1"], color=colors, width=0.6)

    for bar, val in zip(bars, df["f1"]):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.005, f"{val:.3f}",
                ha="center", va="bottom", fontsize=10, color=NAVY, fontweight="bold")

    ax.set_ylabel("F1 Score")
    ax.set_title("F1 Score by Detector and Ensemble", fontsize=13, color=NAVY, fontweight="bold")
    ax.set_ylim(0, max(df["f1"]) * 1.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    out = FIG_DIR / "fig_f1_by_detector.png"
    plt.savefig(out)
    plt.close()
    print(f"Wrote: {out}")


# ---------------------------------------------------------------------------
# Figure 2: Recall heatmap (detector x anomaly type) - the "honest" figure
# ---------------------------------------------------------------------------
def fig2_recall_heatmap():
    df = pd.read_csv(require("metrics_by_type.csv"))
    detector_order = ["Z-score", "IQR", "Isolation Forest", "Ensemble"]
    pivot = df.pivot(index="detector", columns="anomaly_type", values="recall")
    pivot = pivot.reindex(detector_order)

    # Order columns by a sensible difficulty progression if present
    preferred_order = ["sudden_spike", "correlated_multi", "periodic_break",
                       "sustained_elevation", "gradual_drift"]
    cols = [c for c in preferred_order if c in pivot.columns]
    cols += [c for c in pivot.columns if c not in cols]
    pivot = pivot[cols]

    fig, ax = plt.subplots(figsize=(9, 4.5))
    im = ax.imshow(pivot.values, cmap="YlOrRd", vmin=0, vmax=max(0.5, pivot.values.max()),
                   aspect="auto")

    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns, rotation=20, ha="right")
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index)

    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            val = pivot.values[i, j]
            if pd.isna(val):
                continue
            text_color = "white" if val > pivot.values.max() * 0.6 else NAVY
            ax.text(j, i, f"{val:.1%}", ha="center", va="center",
                    color=text_color, fontsize=10)

    ax.set_title("Recall by Detector x Anomaly Type", fontsize=13, color=NAVY, fontweight="bold")
    cbar = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
    cbar.set_label("Recall")
    plt.tight_layout()
    out = FIG_DIR / "fig_recall_heatmap.png"
    plt.savefig(out)
    plt.close()
    print(f"Wrote: {out}")


# ---------------------------------------------------------------------------
# Figure 3: Confusion matrix for the ensemble
# ---------------------------------------------------------------------------
def fig3_confusion_ensemble():
    df = pd.read_csv(require("metrics_overall.csv"))
    row = df[df["detector"] == "Ensemble"]
    if row.empty:
        print("WARNING: no Ensemble row in metrics_overall.csv, skipping fig3")
        return
    row = row.iloc[0]
    tp, fp, fn, tn = int(row["tp"]), int(row["fp"]), int(row["fn"]), int(row["tn"])

    matrix = np.array([[tn, fp], [fn, tp]])
    labels = np.array([["TN", "FP"], ["FN", "TP"]])

    fig, ax = plt.subplots(figsize=(5.5, 5))
    im = ax.imshow(matrix, cmap="Blues")

    for i in range(2):
        for j in range(2):
            color = "white" if matrix[i, j] > matrix.max() * 0.5 else NAVY
            ax.text(j, i, f"{labels[i,j]}\n{matrix[i,j]}", ha="center", va="center",
                    color=color, fontsize=14, fontweight="bold")

    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Predicted Normal", "Predicted Anomaly"])
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["Actual Normal", "Actual Anomaly"])
    ax.set_title("Ensemble Confusion Matrix", fontsize=13, color=NAVY, fontweight="bold")
    plt.tight_layout()
    out = FIG_DIR / "fig_confusion_ensemble.png"
    plt.savefig(out)
    plt.close()
    print(f"Wrote: {out}")


# ---------------------------------------------------------------------------
# Figure 4: SHAP rubric score distribution
# ---------------------------------------------------------------------------
def fig4_shap_distribution():
    path = Path("sample_shap.csv")
    if not path.exists():
        print("WARNING: sample_shap.csv not found, skipping fig4")
        return
    df = pd.read_csv(path)
    df["rubric_score"] = pd.to_numeric(df["rubric_score"], errors="coerce")
    scored = df.dropna(subset=["rubric_score"])
    if scored.empty:
        print("WARNING: no scored rows in sample_shap.csv, skipping fig4")
        return

    counts = scored["rubric_score"].value_counts().reindex([1, 2, 3], fill_value=0)

    fig, ax = plt.subplots(figsize=(6, 5))
    colors = [RED, TEAL, NAVY]
    bars = ax.bar(["1\n(Misleading)", "2\n(Plausible)", "3\n(Domain-aligned)"],
                  counts.values, color=colors, width=0.55)

    for bar, val in zip(bars, counts.values):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.3, str(int(val)),
                ha="center", va="bottom", fontsize=12, fontweight="bold", color=NAVY)

    mean_score = scored["rubric_score"].mean()
    ax.set_ylabel("Count")
    ax.set_title(f"SHAP Attribution Rubric Scores (mean={mean_score:.2f}/3, n={len(scored)})",
                fontsize=12, color=NAVY, fontweight="bold")
    ax.set_ylim(0, counts.max() * 1.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    out = FIG_DIR / "fig_shap_distribution.png"
    plt.savefig(out)
    plt.close()
    print(f"Wrote: {out}")


# ---------------------------------------------------------------------------
# Figure 5: LLM rubric scores per axis (grouped bar with error bars)
# ---------------------------------------------------------------------------
def fig5_llm_scores():
    path = Path("sample_llm.csv")
    if not path.exists():
        print("WARNING: sample_llm.csv not found, skipping fig5")
        return
    df = pd.read_csv(path)
    axes = ["accuracy", "specificity", "actionability"]
    for ax_name in axes:
        df[ax_name] = pd.to_numeric(df[ax_name], errors="coerce")

    scored = df.dropna(subset=axes)
    if scored.empty:
        print("WARNING: no scored rows in sample_llm.csv, skipping fig5")
        return

    means = [scored[a].mean() for a in axes]
    stds = [scored[a].std() for a in axes]

    fig, ax = plt.subplots(figsize=(7, 5))
    x = np.arange(len(axes))
    colors = [DEEP, TEAL, NAVY]
    bars = ax.bar(x, means, yerr=stds, capsize=6, color=colors, width=0.5,
                  error_kw={"ecolor": GREY, "linewidth": 1.5})

    for bar, m in zip(bars, means):
        ax.text(bar.get_x() + bar.get_width() / 2, m + 0.15, f"{m:.2f}",
                ha="center", va="bottom", fontsize=11, fontweight="bold", color=NAVY)

    ax.set_xticks(x)
    ax.set_xticklabels(["Accuracy", "Specificity", "Actionability"])
    ax.set_ylabel("Mean Score (1-5)")
    ax.set_ylim(0, 5.5)
    ax.axhline(3, color=GREY, linestyle="--", linewidth=0.8, alpha=0.6)
    ax.set_title(f"LLM Remediation Rubric Scores (n={len(scored)})",
                fontsize=13, color=NAVY, fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    out = FIG_DIR / "fig_llm_scores.png"
    plt.savefig(out)
    plt.close()
    print(f"Wrote: {out}")


def main():
    print("Generating Phase 6 figures...")
    print()
    fig1_f1_by_detector()
    fig2_recall_heatmap()
    fig3_confusion_ensemble()
    fig4_shap_distribution()
    fig5_llm_scores()
    print()
    print(f"All figures written to: {FIG_DIR.resolve()}")


if __name__ == "__main__":
    main()
