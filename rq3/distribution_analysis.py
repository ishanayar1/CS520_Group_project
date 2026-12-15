import argparse
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from sensitivity_analysis import validate_repositories


RESULTS_DIR = Path(__file__).resolve().parent / "results"

RATE_BINS = [
    "0%",
    "(0%, 20%)",
    "[20%, 40%)",
    "[40%, 60%)",
    "[60%, 80%)",
    "[80%, 100%)",
    "100%",
]


def summarize_distribution(repos):
    repos = validate_repositories(repos)
    rows = []

    for tool, group in repos.groupby("tool", sort=True):
        rates = group["co_change_rate_pct"]
        n = len(group)

        q1 = rates.quantile(0.25)
        q3 = rates.quantile(0.75)

        zero = int(rates.eq(0).sum())
        complete = int(rates.eq(100).sum())
        high = int(rates.ge(80).sum())
        low = int(rates.lt(20).sum())

        single = int(group["total_prs"].eq(1).sum())

        rows.append({
            "tool": tool,
            "repositories": n,
            "total_prs": int(group["total_prs"].sum()),
            "mean_rate_pct": rates.mean(),
            "median_rate_pct": rates.median(),
            "std_rate_pct": rates.std(ddof=1),
            "q1_rate_pct": q1,
            "q3_rate_pct": q3,
            "iqr_pp": q3 - q1,
            "minimum_rate_pct": rates.min(),
            "maximum_rate_pct": rates.max(),
            "zero_cochange_repositories": zero,
            "zero_cochange_repo_pct": 100 * zero / n,
            "complete_cochange_repositories": complete,
            "complete_cochange_repo_pct": 100 * complete / n,
            "high_cochange_repositories": high,
            "high_cochange_repo_pct": 100 * high / n,
            "low_cochange_repositories": low,
            "low_cochange_repo_pct": 100 * low / n,
            "single_pr_repositories": single,
            "single_pr_repo_pct": 100 * single / n,
        })

    return pd.DataFrame(rows)


def classify_rate(rate):
    if rate == 0:
        return "0%"

    if rate == 100:
        return "100%"

    if rate < 20:
        return "(0%, 20%)"

    if rate < 40:
        return "[20%, 40%)"

    if rate < 60:
        return "[40%, 60%)"

    if rate < 80:
        return "[60%, 80%)"

    return "[80%, 100%)"


def calculate_rate_distribution(repos):
    repos = validate_repositories(repos)
    rows = []

    for tool, group in repos.groupby("tool", sort=True):

        group = group.copy()

        group["rate_bin"] = (
            group["co_change_rate_pct"]
            .map(classify_rate)
        )

        for rate_bin in RATE_BINS:

            subset = group.loc[
                group["rate_bin"].eq(rate_bin)
            ]

            rows.append({
                "tool": tool,
                "rate_bin": rate_bin,
                "repositories": len(subset),
                "repository_pct": (
                    100 * len(subset) / len(group)
                ),
                "total_prs": int(
                    subset["total_prs"].sum()
                ),
                "pr_pct": (
                    100 * subset["total_prs"].sum()
                    / group["total_prs"].sum()
                ),
            })

    return pd.DataFrame(rows)


def calculate_tool_overlap(repos):
    repos = validate_repositories(repos)

    groups = {
        tool: group.set_index("repo_name")
        for tool, group in repos.groupby("tool")
    }

    rows = []

    for first, second in combinations(
        sorted(groups), 2
    ):

        first_group = groups[first]
        second_group = groups[second]

        first_repos = set(first_group.index)
        second_repos = set(second_group.index)

        shared = first_repos & second_repos
        union = first_repos | second_repos

        first_shared_prs = int(
            first_group.loc[
                first_group.index.isin(shared),
                "total_prs",
            ].sum()
        )

        second_shared_prs = int(
            second_group.loc[
                second_group.index.isin(shared),
                "total_prs",
            ].sum()
        )

        rows.append({
            "tool_1": first,
            "tool_2": second,
            "tool_1_repositories": len(first_repos),
            "tool_2_repositories": len(second_repos),
            "shared_repositories": len(shared),
            "union_repositories": len(union),
            "jaccard_pct": (
                100 * len(shared) / len(union)
            ),
            "tool_1_shared_repo_pct": (
                100 * len(shared) / len(first_repos)
            ),
            "tool_2_shared_repo_pct": (
                100 * len(shared) / len(second_repos)
            ),
            "tool_1_shared_prs": first_shared_prs,
            "tool_2_shared_prs": second_shared_prs,
            "tool_1_shared_pr_pct": (
                100 * first_shared_prs
                / first_group["total_prs"].sum()
            ),
            "tool_2_shared_pr_pct": (
                100 * second_shared_prs
                / second_group["total_prs"].sum()
            ),
        })

    columns = [
        "tool_1",
        "tool_2",
        "tool_1_repositories",
        "tool_2_repositories",
        "shared_repositories",
        "union_repositories",
        "jaccard_pct",
        "tool_1_shared_repo_pct",
        "tool_2_shared_repo_pct",
        "tool_1_shared_prs",
        "tool_2_shared_prs",
        "tool_1_shared_pr_pct",
        "tool_2_shared_pr_pct",
    ]

    return pd.DataFrame(rows, columns=columns)


def compare_shared_repositories(repos):
    repos = validate_repositories(repos)

    groups = {
        tool: group.set_index("repo_name")
        for tool, group in repos.groupby("tool")
    }

    rows = []

    for first, second in combinations(
        sorted(groups), 2
    ):

        first_group = groups[first]
        second_group = groups[second]

        shared = (
            set(first_group.index)
            & set(second_group.index)
        )

        for repo_name in sorted(shared):

            a = first_group.loc[repo_name]
            b = second_group.loc[repo_name]

            rows.append({
                "tool_1": first,
                "tool_2": second,
                "repo_name": repo_name,
                "tool_1_prs": int(a["total_prs"]),
                "tool_2_prs": int(b["total_prs"]),
                "tool_1_spec_code_prs": int(
                    a["spec_code_prs"]
                ),
                "tool_2_spec_code_prs": int(
                    b["spec_code_prs"]
                ),
                "tool_1_rate_pct": (
                    a["co_change_rate_pct"]
                ),
                "tool_2_rate_pct": (
                    b["co_change_rate_pct"]
                ),
                "difference_pp": (
                    a["co_change_rate_pct"]
                    - b["co_change_rate_pct"]
                ),
            })

    columns = [
        "tool_1",
        "tool_2",
        "repo_name",
        "tool_1_prs",
        "tool_2_prs",
        "tool_1_spec_code_prs",
        "tool_2_spec_code_prs",
        "tool_1_rate_pct",
        "tool_2_rate_pct",
        "difference_pp",
    ]

    return pd.DataFrame(rows, columns=columns)


def analyze(results_dir):
    results_dir = Path(results_dir)

    repos = pd.read_csv(
        results_dir / "tool_repository_statistics.csv"
    )

    summary = summarize_distribution(repos)
    distribution = calculate_rate_distribution(repos)
    overlap = calculate_tool_overlap(repos)
    shared = compare_shared_repositories(repos)

    outputs = {
        "repository_distribution_summary.csv": summary,
        "repository_rate_distribution.csv": distribution,
        "tool_repository_overlap.csv": overlap,
        "shared_repository_comparison.csv": shared,
    }

    for filename, frame in outputs.items():
        path = results_dir / filename
        frame.to_csv(path, index=False)
        print(f"Saved: {path}")

    print("\n===== REPOSITORY DISTRIBUTION =====")

    print(
        summary[
            [
                "tool",
                "repositories",
                "mean_rate_pct",
                "median_rate_pct",
                "iqr_pp",
                "zero_cochange_repo_pct",
                "complete_cochange_repo_pct",
                "high_cochange_repo_pct",
                "single_pr_repo_pct",
            ]
        ].round(2).to_string(index=False)
    )

    print("\n===== TOOL REPOSITORY OVERLAP =====")

    print(
        overlap.loc[
            overlap["shared_repositories"].gt(0),
            [
                "tool_1",
                "tool_2",
                "shared_repositories",
                "jaccard_pct",
                "tool_1_shared_prs",
                "tool_2_shared_prs",
            ],
        ]
        .sort_values(
            "shared_repositories",
            ascending=False,
        )
        .round(2)
        .to_string(index=False)
    )

    print("\n===== OPENSPEC VS SPEC KIT: SHARED REPOSITORIES =====")

    primary = shared.loc[
        shared["tool_1"].eq("openspec")
        & shared["tool_2"].eq("speckit")
    ]

    print(
        primary.round(2).to_string(index=False)
    )

    if not primary.empty:

        print(
            "\nMean within-repository difference: "
            f"{primary['difference_pp'].mean():.2f} pp"
        )

        print(
            "Median within-repository difference: "
            f"{primary['difference_pp'].median():.2f} pp"
        )

        print(
            "Shared repositories: "
            f"{len(primary)}"
        )

        print(
            "Descriptive comparison only; "
            "not a causal or inferential estimate."
        )

    return outputs


def main():
    parser = argparse.ArgumentParser(
        description="RQ3 repository distribution and overlap"
    )

    parser.add_argument(
        "--results-dir",
        type=Path,
        default=RESULTS_DIR,
    )

    args = parser.parse_args()

    analyze(args.results_dir)


if __name__ == "__main__":
    main()
