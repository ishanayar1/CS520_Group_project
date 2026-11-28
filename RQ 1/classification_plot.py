
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


RESULTS_DIR = Path(__file__).resolve().parent / "results"


def main(results_dir=RESULTS_DIR, dataset_label="Curated"):
    figures_dir = results_dir / "figures"
    summary = pd.read_csv(
        results_dir / "summary_statistics.csv"
    )

    figures_dir.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(8, 5))

    bars = ax.bar(
        summary["classification"],
        summary["percentage"],
        color=["#16856B", "#E8AA4D"],
        width=0.55,
    )

    for bar, count, percentage in zip(
        bars,
        summary["count"],
        summary["percentage"],
    ):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.5,
            f"{percentage:.2f}%\n({count:,} PRs)",
            ha="center",
            va="bottom",
            fontsize=11,
            fontweight="bold",
        )

    ax.set_title(
        "Specification and Code Co-Changes",
        fontsize=15,
        fontweight="bold",
        pad=18,
    )

    ax.set_ylabel("Percentage of eligible PRs")
    ax.set_ylim(0, 100)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)

    fig.text(
        0.5,
        0.02,
        f"{dataset_label} SpecMine dataset | Unique PRs | Any-tool classification",
        ha="center",
        fontsize=9,
        color="gray",
    )

    fig.tight_layout(rect=[0, 0.05, 1, 1])

    output = figures_dir / "classification_chart.png"
    fig.savefig(output, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Chart saved to: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate PR classification chart."
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=RESULTS_DIR,
    )
    parser.add_argument(
        "--dataset-label",
        default="Curated",
    )
    args = parser.parse_args()

    main(args.results_dir, args.dataset_label)
