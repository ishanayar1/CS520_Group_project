import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from distribution_analysis import RATE_BINS


RESULTS_DIR = Path(__file__).resolve().parent / "results"

PR_COLOR = "#64748B"
REPO_COLOR = "#16856B"

TOOL_COLORS = {
    "openspec": "#16856B",
    "speckit": "#64748B",
    "claude_code": "#C17C36",
    "conductor": "#8064A2",
}

TOOL_LABELS = {
    "openspec": "OpenSpec",
    "speckit": "Spec Kit",
    "claude_code": "Claude Code",
    "conductor": "Conductor",
    "agent_os": "Agent OS",
    "codex": "Codex",
    "cursor": "Cursor",
    "moai": "MoAI",
    "opencode": "OpenCode",
    "trae": "Trae",
}

PRIMARY_TOOLS = ["openspec", "speckit"]


def label(tool):
    return TOOL_LABELS.get(tool, tool)


def save_figure(fig, path, note=None):
    if note:
        fig.text(
            0.02,
            0.015,
            note,
            fontsize=8,
            color="#475569",
            wrap=True,
        )

    fig.tight_layout(
        rect=[0, 0.07 if note else 0, 1, 1]
    )

    fig.savefig(
        path,
        dpi=300,
        bbox_inches="tight",
        facecolor="white",
    )

    plt.close(fig)

    print(f"Saved: {path}")


def plot_repository_influence(data, path, dataset):
    valid = data.loc[
        data["status"].eq("Available")
    ]

    pivot = valid.pivot(
        index="tool",
        columns="estimator",
        values="maximum_absolute_change_pp",
    )

    pivot = pivot.sort_values(
        "PR-weighted",
        ascending=True,
    )

    y = np.arange(len(pivot))

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.barh(
        y - 0.18,
        pivot["PR-weighted"],
        height=0.34,
        color=PR_COLOR,
        label="PR-weighted",
    )

    ax.barh(
        y + 0.18,
        pivot["Repository-weighted"],
        height=0.34,
        color=REPO_COLOR,
        label="Repository-weighted",
    )

    ax.set_yticks(
        y,
        [label(tool) for tool in pivot.index],
    )

    ax.set_xlabel(
        "Maximum absolute change (percentage points)"
    )

    ax.set_title(
        f"Single-Repository Influence — {dataset}"
    )

    ax.grid(axis="x", alpha=0.2)
    ax.set_axisbelow(True)
    ax.legend()

    save_figure(
        fig,
        path,
        "Maximum change after removing one repository. "
        "Tools with only one repository are excluded.",
    )


def plot_dominant_exclusion(data, path, dataset):
    scenarios = [
        "Baseline",
        "Largest 1",
        "Largest 3",
        "Largest 5",
        "Largest 10%",
    ]

    x = np.arange(len(scenarios))

    fig, axes = plt.subplots(
        1, 2,
        figsize=(13, 5),
        sharey=True,
    )

    estimators = [
        ("pr_weighted_rate_pct", "PR-weighted"),
        ("repo_weighted_rate_pct", "Repository-weighted"),
    ]

    for ax, (column, title) in zip(axes, estimators):

        for tool in PRIMARY_TOOLS:

            subset = (
                data.loc[data["tool"].eq(tool)]
                .set_index("scenario")
                .reindex(scenarios)
            )

            ax.plot(
                x,
                subset[column],
                marker="o",
                linewidth=2,
                color=TOOL_COLORS[tool],
                label=label(tool),
            )

        ax.set_xticks(
            x,
            scenarios,
            rotation=25,
            ha="right",
        )

        ax.set_title(title)
        ax.set_ylim(0, 105)
        ax.grid(axis="y", alpha=0.2)
        ax.legend()

    axes[0].set_ylabel("Co-change rate (%)")

    fig.suptitle(
        f"Dominant Repository Exclusion — {dataset}",
        fontsize=14,
    )

    save_figure(
        fig,
        path,
        "Largest repositories are ranked by eligible PR count. "
        "The largest 10% is rounded up.",
    )


def plot_minimum_activity(data, path, dataset):
    fig, axes = plt.subplots(
        1, 2,
        figsize=(13, 5),
        sharey=True,
    )

    estimators = [
        ("pr_weighted_rate_pct", "PR-weighted"),
        ("repo_weighted_rate_pct", "Repository-weighted"),
    ]

    for ax, (column, title) in zip(axes, estimators):

        for tool in PRIMARY_TOOLS:

            subset = (
                data.loc[data["tool"].eq(tool)]
                .sort_values("minimum_prs")
            )

            x = np.arange(len(subset))

            ax.plot(
                x,
                subset[column],
                marker="o",
                linewidth=2,
                color=TOOL_COLORS[tool],
                label=label(tool),
            )

            for position, (_, row) in enumerate(
                subset.iterrows()
            ):

                ax.annotate(
                    f"n={int(row['repositories'])}",
                    (position, row[column]),
                    xytext=(
                        0,
                        10 if tool == "openspec" else -14,
                    ),
                    textcoords="offset points",
                    ha="center",
                    fontsize=8,
                    color=TOOL_COLORS[tool],
                )

            ax.set_xticks(
                x,
                subset["minimum_prs"],
            )

        ax.set_title(title)
        ax.set_xlabel("Minimum eligible PRs per repository")
        ax.set_ylim(0, 105)
        ax.grid(axis="y", alpha=0.2)
        ax.legend(loc="lower left")

    axes[0].set_ylabel("Co-change rate (%)")

    fig.suptitle(
        f"Minimum Repository Activity — {dataset}",
        fontsize=14,
    )

    save_figure(
        fig,
        path,
        "n denotes the number of retained repositories. "
        "Each threshold selects a different repository population.",
    )


def plot_rate_distribution(data, path, dataset):
    pivot = data.pivot(
        index="tool",
        columns="rate_bin",
        values="repository_pct",
    ).reindex(columns=RATE_BINS)

    counts = data.groupby("tool")["repositories"].sum()

    order = counts.sort_values(
        ascending=True
    ).index

    pivot = pivot.reindex(order)

    colors = [
        "#9F3434",
        "#D97757",
        "#E5B66A",
        "#CBD5E1",
        "#9AB8AE",
        "#5C9D89",
        "#16856B",
    ]

    fig, ax = plt.subplots(figsize=(12, 7))

    left = np.zeros(len(pivot))

    for rate_bin, color in zip(RATE_BINS, colors):

        values = pivot[rate_bin].to_numpy()

        ax.barh(
            np.arange(len(pivot)),
            values,
            left=left,
            color=color,
            label=rate_bin,
            edgecolor="white",
            linewidth=0.4,
        )

        left += values

    ax.set_yticks(
        np.arange(len(pivot)),
        [
            f"{label(tool)} (n={counts[tool]})"
            for tool in pivot.index
        ],
    )

    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of repositories (%)")

    ax.set_title(
        f"Repository Co-change Distribution — {dataset}"
    )

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.12),
        ncol=4,
        fontsize=8,
    )

    save_figure(
        fig,
        path,
        "Repositories receive equal weight. Single-PR "
        "repositories necessarily have rates of 0% or 100%.",
    )


def plot_tool_overlap(data, path, dataset):
    tools = sorted(
        set(data["tool_1"]) | set(data["tool_2"])
    )

    matrix = pd.DataFrame(
        np.zeros((len(tools), len(tools))),
        index=tools,
        columns=tools,
    )

    for _, row in data.iterrows():

        first = row["tool_1"]
        second = row["tool_2"]

        matrix.loc[first, second] = row["shared_repositories"]
        matrix.loc[second, first] = row["shared_repositories"]

    values = matrix.to_numpy(copy=True)

    np.fill_diagonal(values, np.nan)

    fig, ax = plt.subplots(figsize=(10, 8))

    image = ax.imshow(
        values,
        cmap="Blues",
        vmin=0,
        vmax=max(1, np.nanmax(values)),
    )

    for i in range(len(tools)):
        for j in range(len(tools)):

            if i == j:
                text = "-"
                color = "#475569"
            else:
                value = int(values[i, j])
                text = str(value)
                color = (
                    "white"
                    if value > np.nanmax(values) / 2
                    else "#334155"
                )

            ax.text(
                j,
                i,
                text,
                ha="center",
                va="center",
                fontsize=9,
                color=color,
            )

    ax.set_xticks(
        np.arange(len(tools)),
        [label(tool) for tool in tools],
        rotation=45,
        ha="right",
    )

    ax.set_yticks(
        np.arange(len(tools)),
        [label(tool) for tool in tools],
    )

    ax.set_title(
        f"Shared Repositories Across Tools — {dataset}"
    )

    fig.colorbar(
        image,
        ax=ax,
        label="Shared repository count",
        shrink=0.8,
    )

    save_figure(
        fig,
        path,
        "Overlap is based on repositories containing eligible "
        "PRs for both tools. It does not imply simultaneous use.",
    )


def plot_tool_difference(data, samples, path, dataset):
    fig, axes = plt.subplots(
        1, 2,
        figsize=(13, 5),
        sharey=True,
    )

    estimators = [
        (
            "PR-weighted",
            "pr_weighted_difference_pp",
            PR_COLOR,
        ),
        (
            "Repository-weighted",
            "repo_weighted_difference_pp",
            REPO_COLOR,
        ),
    ]

    for ax, (estimator, column, color) in zip(
        axes, estimators
    ):

        row = data.loc[
            data["estimator"].eq(estimator)
        ].iloc[0]

        lower = row["ci95_lower_pp"]
        upper = row["ci95_upper_pp"]
        estimate = row["difference_pp"]

        ax.hist(
            samples[column],
            bins=40,
            density=True,
            color=color,
            alpha=0.75,
            edgecolor="white",
            linewidth=0.3,
        )

        ax.axvspan(
            lower,
            upper,
            color=color,
            alpha=0.12,
            label="95% bootstrap interval",
        )

        ax.axvline(
            0,
            color="#111827",
            linestyle="--",
            linewidth=1.5,
            label="Zero difference",
        )

        ax.axvline(
            estimate,
            color="#B45309",
            linewidth=2,
            label="Observed difference",
        )

        ax.set_title(
            f"{estimator}\n"
            f"{estimate:+.3f} pp "
            f"[{lower:.2f}, {upper:.2f}]"
        )

        ax.set_xlabel(
            "OpenSpec minus Spec Kit (percentage points)"
        )

        ax.legend(fontsize=8)

    limits = [
        ax.get_xlim()
        for ax in axes
    ]

    shared_limits = (
        min(limit[0] for limit in limits),
        max(limit[1] for limit in limits),
    )

    for ax in axes:
        ax.set_xlim(shared_limits)

    axes[0].set_ylabel("Bootstrap density")

    fig.suptitle(
        f"Joint Clustered Tool Comparison — {dataset}",
        fontsize=14,
    )

    save_figure(
        fig,
        path,
        "Repository clusters are resampled jointly across "
        "tools. An interval containing zero does not establish "
        "equivalence.",
    )


def generate_plots(results_dir, dataset_label):
    results_dir = Path(results_dir)

    figures = results_dir / "figures"
    figures.mkdir(parents=True, exist_ok=True)

    def read(filename):
        return pd.read_csv(results_dir / filename)

    plot_repository_influence(
        read("repository_influence_summary.csv"),
        figures / "repository_influence.png",
        dataset_label,
    )

    plot_dominant_exclusion(
        read("dominant_repository_exclusion.csv"),
        figures / "dominant_repository_sensitivity.png",
        dataset_label,
    )

    plot_minimum_activity(
        read("minimum_activity_sensitivity.csv"),
        figures / "minimum_activity_sensitivity.png",
        dataset_label,
    )

    plot_rate_distribution(
        read("repository_rate_distribution.csv"),
        figures / "repository_rate_distribution.png",
        dataset_label,
    )

    plot_tool_overlap(
        read("tool_repository_overlap.csv"),
        figures / "tool_repository_overlap.png",
        dataset_label,
    )

    plot_tool_difference(
        read("tool_difference_bootstrap.csv"),
        read("tool_difference_bootstrap_samples.csv"),
        figures / "tool_difference_bootstrap.png",
        dataset_label,
    )


def main():
    parser = argparse.ArgumentParser(
        description="RQ3 sensitivity and comparison plots"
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


if __name__ == "__main__":
    main()
