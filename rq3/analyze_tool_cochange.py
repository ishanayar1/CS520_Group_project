import argparse
import math
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "specmine-official" / "data"
RESULTS_DIR = BASE_DIR / "results"
PR_KEYS = ["repo_name", "pr_number"]
TOOL_PR_KEYS = ["tool", *PR_KEYS]


def wilson_interval(successes, total, z=1.96):
    if total <= 0:
        raise ValueError("The Wilson interval requires at least one observation.")

    rate = successes / total
    denominator = 1 + z**2 / total
    center = (rate + z**2 / (2 * total)) / denominator
    margin = (
        z
        * math.sqrt(rate * (1 - rate) / total + z**2 / (4 * total**2))
        / denominator
    )
    return max(0.0, center - margin), min(1.0, center + margin)


def classify_tool_prs(prs):
    required_columns = {
        "tool",
        "repo_name",
        "pr_number",
        "n_spec_files",
        "touches_code",
    }
    missing_columns = required_columns - set(prs.columns)
    if missing_columns:
        raise ValueError(
            "Missing required columns: " + ", ".join(sorted(missing_columns))
        )

    spec_file_counts = pd.to_numeric(prs["n_spec_files"], errors="coerce")
    eligible = prs.loc[spec_file_counts > 0].copy()
    if eligible.empty:
        raise ValueError("No pull requests with specification-file changes found.")

    required_values = ["tool", *PR_KEYS, "touches_code"]
    if eligible[required_values].isna().any().any():
        raise ValueError(
            "Eligible pull requests must have tool, repository, PR number, "
            "and touches_code values."
        )

    eligible["touches_code"] = pd.to_numeric(
        eligible["touches_code"], errors="coerce"
    )
    if eligible["touches_code"].isna().any() or not eligible[
        "touches_code"
    ].isin([0, 1]).all():
        raise ValueError("touches_code must contain only 0 or 1 for eligible PRs.")

    eligible["tool"] = eligible["tool"].astype(str)
    if eligible["tool"].str.strip().eq("").any():
        raise ValueError("Eligible pull requests must have a non-empty tool name.")

    tools_per_pr = eligible.groupby(PR_KEYS)["tool"].nunique()
    classified = (
        eligible.groupby(TOOL_PR_KEYS, as_index=False)
        .agg(
            touches_code=("touches_code", "max"),
            source_records=("touches_code", "size"),
            classification_conflict=("touches_code", lambda values: values.nunique() > 1),
        )
    )
    classified["n_tools"] = [
        int(tools_per_pr.loc[(row.repo_name, row.pr_number)])
        for row in classified.itertuples()
    ]
    classified["classification"] = classified["touches_code"].map(
        {1: "Spec + Code", 0: "Spec Only"}
    )

    summary_rows = []
    for tool, group in classified.groupby("tool"):
        eligible_prs = len(group)
        spec_code_prs = int(group["touches_code"].eq(1).sum())
        spec_only_prs = int(group["touches_code"].eq(0).sum())
        lower, upper = wilson_interval(spec_code_prs, eligible_prs)
        summary_rows.append(
            {
                "tool": tool,
                "eligible_prs": eligible_prs,
                "spec_code_prs": spec_code_prs,
                "spec_only_prs": spec_only_prs,
                "co_change_rate_pct": 100 * spec_code_prs / eligible_prs,
                "ci95_lower_pct": 100 * lower,
                "ci95_upper_pct": 100 * upper,
                "multi_tool_prs": int(group["n_tools"].gt(1).sum()),
                "classification_conflicts": int(
                    group["classification_conflict"].sum()
                ),
            }
        )

    summary = pd.DataFrame(summary_rows).sort_values(
        ["co_change_rate_pct", "tool"], ascending=[False, True]
    )
    return classified, summary


def plot_tool_cochange(summary, output_path, dataset_label):
    plot_data = summary.sort_values(
        ["co_change_rate_pct", "tool"], ascending=[True, True]
    )
    fig_height = max(4.5, 0.55 * len(plot_data) + 1.8)
    fig, ax = plt.subplots(figsize=(10, fig_height))

    rates = plot_data["co_change_rate_pct"]
    lower_errors = rates - plot_data["ci95_lower_pct"]
    upper_errors = plot_data["ci95_upper_pct"] - rates
    bars = ax.barh(
        plot_data["tool"],
        rates,
        color="#16856B",
        xerr=[lower_errors, upper_errors],
        capsize=3,
        error_kw={"elinewidth": 1.2, "ecolor": "#34495E"},
    )

    for bar, row in zip(bars, plot_data.itertuples()):
        ax.text(
            min(row.ci95_upper_pct + 1.2, 108),
            bar.get_y() + bar.get_height() / 2,
            f"{row.co_change_rate_pct:.1f}% (n={row.eligible_prs:,})",
            va="center",
            fontsize=9,
        )

    ax.set_title(
        "Specification–Code Co-Change Rate by SDD Tool",
        fontsize=14,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Eligible specification-changing PRs that also change code (%)")
    ax.set_xlim(0, 112)
    ax.grid(axis="x", alpha=0.2)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.text(
        0.5,
        0.01,
        f"{dataset_label} SpecMine data | 95% Wilson confidence intervals | "
        "Unique PRs per tool",
        ha="center",
        fontsize=9,
        color="gray",
    )
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def analyze(data_dir=DATA_DIR, results_dir=RESULTS_DIR, dataset_label="Curated"):
    prs = pd.read_parquet(data_dir / "pull_requests.parquet")
    classified, summary = classify_tool_prs(prs)

    results_dir.mkdir(parents=True, exist_ok=True)
    classified.to_csv(results_dir / "classified_tool_prs.csv", index=False)
    summary.to_csv(results_dir / "summary_statistics.csv", index=False)
    chart_path = results_dir / "figures" / "co_change_by_tool.png"
    plot_tool_cochange(summary, chart_path, dataset_label)

    print("===== RQ3 RESULTS =====")
    print(summary.to_string(index=False, float_format="%.2f"))
    print("\nResults saved to:", results_dir)
    return classified, summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compare specification-code co-change rates by SDD tool."
    )
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    parser.add_argument("--dataset-label", default="Curated")
    args = parser.parse_args()

    analyze(args.data_dir, args.results_dir, args.dataset_label)
