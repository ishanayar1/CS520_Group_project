from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
CURATED_DIR = BASE_DIR / "results"
FULL_DIR = BASE_DIR / "results_full"
FIGURES_DIR = FULL_DIR / "figures"

PR_KEYS = ["repo_name", "pr_number"]


def main():
    curated = pd.read_csv(
        CURATED_DIR / "classified_prs.csv"
    )

    full = pd.read_csv(
        FULL_DIR / "classified_prs.csv"
    )

    comparison = full.merge(
        curated[PR_KEYS],
        on=PR_KEYS,
        how="left",
        indicator=True,
        validate="one_to_one",
    )

    additional = comparison[
        comparison["_merge"] == "left_only"
    ]

    datasets = {
        "Curated": curated,
        "Additional PRs": additional,
        "Full": full,
    }

    rows = []

    for name, data in datasets.items():
        total = len(data)

        spec_code = int(
            data["classification"].eq("Spec + Code").sum()
        )

        spec_only = int(
            data["classification"].eq("Spec Only").sum()
        )

        assert spec_code + spec_only == total

        rows.append({
            "dataset": name,
            "total_prs": total,
            "spec_code": spec_code,
            "spec_only": spec_only,
            "spec_code_pct": 100 * spec_code / total,
            "spec_only_pct": 100 * spec_only / total,
        })

    summary = pd.DataFrame(rows)

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    summary.to_csv(
        FULL_DIR / "dataset_comparison.csv",
        index=False,
    )

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.barh(
        summary["dataset"],
        summary["spec_code_pct"],
        color="#16856B",
        label="Spec + Code",
        height=0.55,
    )

    ax.barh(
        summary["dataset"],
        summary["spec_only_pct"],
        left=summary["spec_code_pct"],
        color="#E8AA4D",
        label="Spec Only",
        height=0.55,
    )

    for i, row in summary.iterrows():
        ax.text(
            row["spec_code_pct"] / 2,
            i,
            f'{row["spec_code_pct"]:.2f}%',
            ha="center",
            va="center",
            color="white",
            fontweight="bold",
        )

        ax.text(
            row["spec_code_pct"] + row["spec_only_pct"] / 2,
            i,
            f'{row["spec_only_pct"]:.2f}%',
            ha="center",
            va="center",
            fontweight="bold",
        )

    ax.set_yticks(range(len(summary)))
    ax.set_yticklabels([
        f'{row["dataset"]}\n(n={row["total_prs"]:,})'
        for _, row in summary.iterrows()
    ])

    ax.set_xlim(0, 100)
    ax.set_xlabel("Percentage of eligible PRs")
    ax.set_title(
        "Specification and Code Co-Changes Across Datasets",
        fontsize=14,
        fontweight="bold",
        pad=18,
    )

    ax.invert_yaxis()
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.15),
        ncol=2,
        frameon=False,
    )

    fig.tight_layout()

    output = FIGURES_DIR / "dataset_comparison.png"
    fig.savefig(output, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(summary.to_string(index=False))
    print(f"\nChart saved to: {output}")


if __name__ == "__main__":
    main()
