"""Visualizations for repository heterogeneity and confidence intervals."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
CURATED_DIR = BASE_DIR / "results"
FULL_DIR = BASE_DIR / "results_full"
FIGURES_DIR = FULL_DIR / "figures"

CURATED_COLOR = "#6495C8"
FULL_COLOR = "#16856B"


def save_figure(fig, filename):
    output = FIGURES_DIR / filename

    fig.tight_layout()
    fig.savefig(output, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print("Chart saved to:", output)


def plot_distribution(curated, full):
    fig, ax = plt.subplots(figsize=(9, 5))

    bins = np.linspace(0, 100, 11)

    for label, data, color in [
        ("Curated", curated, CURATED_COLOR),
        ("Full", full, FULL_COLOR),
    ]:
        rates = data["co_change_rate"]

        ax.hist(
            rates,
            bins=bins,
            weights=np.ones(len(rates)) * 100 / len(rates),
            histtype="step",
            linewidth=2.5,
            color=color,
            label=f"{label} (n={len(rates)})",
        )

    ax.set_title(
        "Distribution of Repository Co-Change Rates",
        fontsize=14,
        fontweight="bold",
    )

    ax.set_xlabel("Repository co-change rate (%)")
    ax.set_ylabel("Percentage of repositories")
    ax.set_xlim(0, 100)
    ax.set_xticks(np.arange(0, 101, 10))

    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    save_figure(fig, "repository_distribution.png")


def plot_weighted_comparison(curated_ci, full_ci):
    fig, ax = plt.subplots(figsize=(8, 5))

    x = np.arange(2)
    width = 0.32

    for data, offset, label, color in [
        (curated_ci, -width / 2, "Curated", CURATED_COLOR),
        (full_ci, width / 2, "Full", FULL_COLOR),
    ]:
        data = data.set_index("estimator").loc[
            ["PR-weighted", "Repository-weighted"]
        ]

        bars = ax.bar(
            x + offset,
            data["estimate_pct"],
            width,
            label=label,
            color=color,
        )

        for bar in bars:
            height = bar.get_height()

            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height + 1.5,
                f"{height:.2f}%",
                ha="center",
                fontsize=10,
                fontweight="bold",
            )

    ax.set_xticks(x)
    ax.set_xticklabels([
        "PR-weighted",
        "Repository-weighted",
    ])

    ax.set_ylim(0, 100)
    ax.set_ylabel("Co-change rate (%)")

    ax.set_title(
        "PR-Weighted vs. Repository-Weighted Co-Change Rates",
        fontsize=13,
        fontweight="bold",
    )

    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    save_figure(fig, "weighted_comparison.png")


def plot_confidence_intervals(curated_ci, full_ci):
    fig, ax = plt.subplots(figsize=(9, 5))

    rows = []

    for label, data, color in [
        ("Curated", curated_ci, CURATED_COLOR),
        ("Full", full_ci, FULL_COLOR),
    ]:
        for _, row in data.iterrows():
            rows.append({
                "label": f"{label} - {row['estimator']}",
                "estimate": row["estimate_pct"],
                "lower": row["ci_95_lower"],
                "upper": row["ci_95_upper"],
                "color": color,
            })

    for i, row in enumerate(rows):
        estimate = row["estimate"]
        lower = row["lower"]
        upper = row["upper"]

        ax.errorbar(
            estimate,
            i,
            xerr=[
                [estimate - lower],
                [upper - estimate],
            ],
            fmt="o",
            color=row["color"],
            capsize=5,
            markersize=7,
            linewidth=2,
        )

        ax.text(
            upper + 0.5,
            i,
            f"[{lower:.2f}, {upper:.2f}]",
            va="center",
            fontsize=9,
        )

    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([row["label"] for row in rows])
    ax.invert_yaxis()

    lower_bound = min(row["lower"] for row in rows)
    upper_bound = max(row["upper"] for row in rows)

    ax.set_xlim(
        max(0, lower_bound - 5),
        upper_bound + 12,
    )

    ax.set_xlabel("Co-change rate (%)")

    ax.set_title(
        "95% Repository-Clustered Bootstrap Confidence Intervals",
        fontsize=12,
        fontweight="bold",
    )

    ax.grid(axis="x", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    save_figure(fig, "confidence_intervals.png")


def main():
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    curated = pd.read_csv(
        CURATED_DIR / "repository_statistics.csv"
    )

    full = pd.read_csv(
        FULL_DIR / "repository_statistics.csv"
    )

    curated_ci = pd.read_csv(
        CURATED_DIR / "bootstrap_confidence_intervals.csv"
    )

    full_ci = pd.read_csv(
        FULL_DIR / "bootstrap_confidence_intervals.csv"
    )

    plot_distribution(curated, full)
    plot_weighted_comparison(curated_ci, full_ci)
    plot_confidence_intervals(curated_ci, full_ci)


if __name__ == "__main__":
    main()
