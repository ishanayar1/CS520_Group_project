import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"

PR_COLOR = "#64748B"
REPO_COLOR = "#16856B"
SECONDARY_COLOR = "#B8C4CE"

TOOL_NAMES = {
    "openspec": "OpenSpec",
    "speckit": "Spec Kit",
    "moai": "MoAI",
    "claude_code": "Claude Code",
    "conductor": "Conductor",
    "codex": "Codex",
    "agent_os": "Agent OS",
    "opencode": "OpenCode",
    "trae": "Trae",
    "cursor": "Cursor",
}


def tool_labels(tools):
    return [
        TOOL_NAMES.get(tool, tool)
        for tool in tools
    ]


def format_axis(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", alpha=0.2)
    ax.set_axisbelow(True)


def save_figure(fig, output_path, note):
    output_path.parent.mkdir(
        parents=True, exist_ok=True
    )

    fig.text(
        0.5,
        0.015,
        note,
        ha="center",
        fontsize=9,
        color="#555555",
    )

    fig.tight_layout(rect=[0, 0.06, 1, 1])

    fig.savefig(
        output_path,
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(fig)


def plot_repository_coverage(
    summary, output_path, dataset_label
):
    data = summary.sort_values(
        "total_repositories",
        ascending=True,
    )

    y = np.arange(len(data))

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.barh(
        y,
        data["total_repositories"],
        color=REPO_COLOR,
        height=0.65,
    )

    ax.set_yticks(y)
    ax.set_yticklabels(tool_labels(data["tool"]))

    for bar, row in zip(bars, data.itertuples()):
        ax.annotate(
            f"{row.total_repositories} repos "
            f"({row.total_prs:,} PRs)",
            (
                bar.get_width(),
                bar.get_y() + bar.get_height() / 2,
            ),
            xytext=(5, 0),
            textcoords="offset points",
            va="center",
            fontsize=9,
        )

    ax.set_xlim(
        0,
        data["total_repositories"].max() * 1.45,
    )

    ax.set_title(
        "Repository Coverage by SDD Tool",
        fontweight="bold",
    )

    ax.set_xlabel("Number of repositories")

    format_axis(ax)

    save_figure(
        fig,
        output_path,
        f"{dataset_label} SpecMine dataset | "
        "Eligible specification-changing PRs",
    )


def plot_repository_concentration(
    summary, output_path, dataset_label
):
    data = summary.sort_values(
        "largest_repo_share_pct",
        ascending=True,
    )

    y = np.arange(len(data))

    fig, ax = plt.subplots(figsize=(10, 6))

    largest = data["largest_repo_share_pct"]

    other_top_three = (
        data["top_3_repo_share_pct"] - largest
    )

    remaining = (
        100 - data["top_3_repo_share_pct"]
    ).clip(lower=0)

    ax.barh(
        y,
        largest,
        color=REPO_COLOR,
        label="Largest repository",
    )

    ax.barh(
        y,
        other_top_three,
        left=largest,
        color=PR_COLOR,
        label="Next two largest repositories",
    )

    ax.barh(
        y,
        remaining,
        left=data["top_3_repo_share_pct"],
        color=SECONDARY_COLOR,
        label="Remaining repositories",
    )

    ax.set_yticks(y)
    ax.set_yticklabels(tool_labels(data["tool"]))

    for i, row in enumerate(data.itertuples()):
        ax.text(
            102,
            i,
            f"R={row.total_repositories}, "
            f"Eff={row.effective_repository_count:.1f}",
            va="center",
            fontsize=8,
        )

    ax.set_xlim(0, 128)
    ax.set_xticks(np.arange(0, 101, 20))

    ax.set_xlabel("Share of eligible PRs (%)")

    ax.set_title(
        "Repository Concentration by SDD Tool",
        fontweight="bold",
    )

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.13),
        ncol=3,
        fontsize=8,
        frameon=False,
    )

    format_axis(ax)

    save_figure(
        fig,
        output_path,
        f"{dataset_label} SpecMine dataset | "
        "R = repository count; Eff = inverse HHI",
    )


def plot_weighted_comparison(
    summary, output_path, dataset_label
):
    data = summary.sort_values(
        "total_repositories",
        ascending=True,
    )

    y = np.arange(len(data))
    height = 0.32

    fig, ax = plt.subplots(figsize=(10, 7))

    pr_bars = ax.barh(
        y - height / 2,
        data["pr_weighted_rate_pct"],
        height=height,
        color=PR_COLOR,
        label="PR-weighted",
    )

    repo_bars = ax.barh(
        y + height / 2,
        data["repo_weighted_rate_pct"],
        height=height,
        color=REPO_COLOR,
        label="Repository-weighted",
    )

    ax.bar_label(
        pr_bars,
        fmt="%.1f%%",
        padding=3,
        fontsize=8,
    )

    ax.bar_label(
        repo_bars,
        fmt="%.1f%%",
        padding=3,
        fontsize=8,
    )

    labels = [
        f"{TOOL_NAMES.get(row.tool, row.tool)} "
        f"(R={row.total_repositories})"
        for row in data.itertuples()
    ]

    ax.set_yticks(y)
    ax.set_yticklabels(labels)

    ax.set_xlim(0, 115)
    ax.set_xticks(np.arange(0, 101, 20))

    ax.set_xlabel("Specification-code co-change rate (%)")

    ax.set_title(
        "PR-Weighted vs. Repository-Weighted Co-Change",
        fontweight="bold",
    )

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.10),
        ncol=2,
        frameon=False,
    )

    format_axis(ax)

    save_figure(
        fig,
        output_path,
        f"{dataset_label} SpecMine dataset | "
        "R = number of repositories",
    )


def plot_bootstrap_intervals(
    intervals, output_path, dataset_label
):
    data = intervals.loc[
        intervals["ci95_lower_pct"].notna()
        & intervals["ci95_upper_pct"].notna()
    ].copy()

    if data.empty:
        raise ValueError(
            "No bootstrap intervals available."
        )

    tools = (
        data[["tool", "total_repositories"]]
        .drop_duplicates()
        .sort_values(
            "total_repositories",
            ascending=True,
        )
    )

    y = np.arange(len(tools))

    fig, ax = plt.subplots(
        figsize=(10, max(4, len(tools) * 1.1 + 2))
    )

    estimators = [
        ("PR-weighted", PR_COLOR, -0.15),
        ("Repository-weighted", REPO_COLOR, 0.15),
    ]

    for estimator, color, offset in estimators:
        subset = (
            data.loc[data["estimator"] == estimator]
            .set_index("tool")
            .reindex(tools["tool"])
        )

        estimates = subset["estimate_pct"].to_numpy()

        lower_errors = (
            estimates
            - subset["ci95_lower_pct"].to_numpy()
        )

        upper_errors = (
            subset["ci95_upper_pct"].to_numpy()
            - estimates
        )

        ax.errorbar(
            estimates,
            y + offset,
            xerr=[
                np.maximum(lower_errors, 0),
                np.maximum(upper_errors, 0),
            ],
            fmt="o",
            color=color,
            capsize=4,
            markersize=6,
            linewidth=1.8,
            label=estimator,
        )

    labels = []

    for row in tools.itertuples():
        name = TOOL_NAMES.get(row.tool, row.tool)

        status = (
            "Exploratory"
            if row.total_repositories < 50
            else "Primary"
        )

        labels.append(
            f"{name} (R={row.total_repositories})"
            f"\n{status}"
        )

    ax.set_yticks(y)
    ax.set_yticklabels(labels)

    ax.set_xlim(0, 102)
    ax.set_xticks(np.arange(0, 101, 10))

    ax.set_xlabel("Specification-code co-change rate (%)")

    ax.set_title(
        "Repository-Clustered Bootstrap Intervals",
        fontweight="bold",
    )

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.13),
        ncol=2,
        frameon=False,
    )

    format_axis(ax)

    save_figure(
        fig,
        output_path,
        f"{dataset_label} SpecMine dataset | "
        "95% percentile intervals | "
        "Tools with fewer than 20 repositories omitted",
    )


def generate_plots(results_dir, dataset_label):
    summary = pd.read_csv(
        results_dir / "tool_repository_summary.csv"
    )

    intervals = pd.read_csv(
        results_dir / "tool_bootstrap_confidence_intervals.csv"
    )

    figures_dir = results_dir / "figures"

    figures = [
        (
            plot_repository_coverage,
            summary,
            "repository_coverage.png",
        ),
        (
            plot_repository_concentration,
            summary,
            "repository_concentration.png",
        ),
        (
            plot_weighted_comparison,
            summary,
            "repository_weighted_comparison.png",
        ),
        (
            plot_bootstrap_intervals,
            intervals,
            "repository_bootstrap_intervals.png",
        ),
    ]

    for function, data, filename in figures:
        output_path = figures_dir / filename

        function(
            data,
            output_path,
            dataset_label,
        )

        print(f"Saved: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate RQ3 repository-level figures."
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

    generate_plots(
        args.results_dir,
        args.dataset_label,
    )
