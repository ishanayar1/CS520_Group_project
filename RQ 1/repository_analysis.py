"""Repository-level heterogeneity analysis for RQ1."""

import argparse
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
PR_KEYS = ["repo_name", "pr_number"]


def calculate_repository_statistics(prs):
    required = PR_KEYS + ["classification"]

    if prs[required].isna().any().any():
        raise ValueError("Missing required PR values.")

    if prs.empty:
        raise ValueError("No eligible PRs.")

    if prs.duplicated(PR_KEYS).any():
        raise ValueError("Duplicate PRs detected.")

    if not prs["classification"].isin(
        ["Spec + Code", "Spec Only"]
    ).all():
        raise ValueError("Invalid classification.")

    data = prs.assign(
        spec_code=prs["classification"]
        .eq("Spec + Code")
        .astype(int)
    )

    repos = data.groupby(
        "repo_name", as_index=False
    ).agg(
        total_prs=("pr_number", "size"),
        spec_code=("spec_code", "sum"),
    )

    repos["spec_only"] = (
        repos["total_prs"] - repos["spec_code"]
    )

    repos["co_change_rate"] = (
        100 * repos["spec_code"] / repos["total_prs"]
    )

    return repos.sort_values(
        ["total_prs", "repo_name"],
        ascending=[False, True],
    ).reset_index(drop=True)


def summarize_repositories(repos):
    rates = repos["co_change_rate"]

    q1 = rates.quantile(0.25)
    q3 = rates.quantile(0.75)

    summary = {
        "total_repositories": len(repos),
        "total_prs": repos["total_prs"].sum(),
        "spec_code_prs": repos["spec_code"].sum(),
        "spec_only_prs": repos["spec_only"].sum(),
        "pr_weighted_rate": (
            100 * repos["spec_code"].sum()
            / repos["total_prs"].sum()
        ),
        "repo_weighted_rate": rates.mean(),
        "median_repo_rate": rates.median(),
        "std_repo_rate": rates.std(),
        "q1_repo_rate": q1,
        "q3_repo_rate": q3,
        "iqr_repo_rate": q3 - q1,
        "min_repo_rate": rates.min(),
        "max_repo_rate": rates.max(),
        "repos_with_zero_cochange": int(
            rates.eq(0).sum()
        ),
        "repos_with_all_cochange": int(
            rates.eq(100).sum()
        ),
        "repos_above_50_pct": int(
            rates.gt(50).sum()
        ),
        "repos_at_least_80_pct": int(
            rates.ge(80).sum()
        ),
        "repos_with_one_pr": int(
            repos["total_prs"].eq(1).sum()
        ),
        "median_prs_per_repo": (
            repos["total_prs"].median()
        ),
        "max_prs_per_repo": (
            repos["total_prs"].max()
        ),
    }

    return pd.DataFrame(
        summary.items(),
        columns=["metric", "value"],
    )


def main(results_dir):
    prs = pd.read_csv(
        results_dir / "classified_prs.csv"
    )

    repos = calculate_repository_statistics(prs)
    summary = summarize_repositories(repos)

    repos.to_csv(
        results_dir / "repository_statistics.csv",
        index=False,
    )

    summary.to_csv(
        results_dir / "repository_summary.csv",
        index=False,
    )

    print("===== REPOSITORY-LEVEL ANALYSIS =====")
    print(summary.to_string(
        index=False,
        float_format="%.4f",
    ))

    print("\n===== PRS PER REPOSITORY =====")
    print(repos["total_prs"].describe())

    print("\n===== TOP 10 REPOSITORIES =====")
    print(repos.head(10).to_string(index=False))

    print("\nResults saved to:", results_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Analyze repository-level heterogeneity."
    )

    parser.add_argument(
        "--results-dir",
        type=Path,
        default=BASE_DIR / "results_full",
    )

    args = parser.parse_args()
    main(args.results_dir)
