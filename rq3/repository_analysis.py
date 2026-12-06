import argparse
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "specmine-official" / "data"
RESULTS_DIR = BASE_DIR / "results"

PR_KEYS = ["repo_name", "pr_number"]
TOOL_PR_KEYS = ["tool", *PR_KEYS]


def classify_tool_prs(prs):
    required = {
        "tool",
        "repo_name",
        "pr_number",
        "n_spec_files",
        "touches_code",
    }

    missing = required - set(prs.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    spec_counts = pd.to_numeric(
        prs["n_spec_files"], errors="coerce"
    )

    if spec_counts.isna().any() or (spec_counts < 0).any():
        raise ValueError("Invalid specification-file counts.")

    eligible = prs.loc[spec_counts > 0].copy()

    if eligible.empty:
        raise ValueError("No eligible PRs found.")

    required_values = TOOL_PR_KEYS + ["touches_code"]

    if eligible[required_values].isna().any().any():
        raise ValueError("Missing values in eligible PR records.")

    eligible["touches_code"] = pd.to_numeric(
        eligible["touches_code"], errors="coerce"
    )

    if not eligible["touches_code"].isin([0, 1]).all():
        raise ValueError("touches_code must contain only 0 or 1.")

    for column in ["tool", "repo_name"]:
        if eligible[column].astype(str).str.strip().eq("").any():
            raise ValueError(f"Empty values in {column}.")

    classified = (
        eligible.groupby(TOOL_PR_KEYS, as_index=False)
        .agg(touches_code=("touches_code", "max"))
    )

    return classified


def calculate_repository_statistics(classified):
    required = set(TOOL_PR_KEYS + ["touches_code"])

    if not required.issubset(classified.columns):
        raise ValueError("Missing classification columns.")

    if classified.empty:
        raise ValueError("Classification data is empty.")

    if classified[list(required)].isna().any().any():
        raise ValueError("Missing classification values.")

    if classified.duplicated(TOOL_PR_KEYS).any():
        raise ValueError("Duplicate tool-PR records.")

    if not classified["touches_code"].isin([0, 1]).all():
        raise ValueError("Invalid co-change indicator.")

    repos = (
        classified.groupby(
            ["tool", "repo_name"], as_index=False
        )
        .agg(
            total_prs=("touches_code", "size"),
            spec_code_prs=("touches_code", "sum"),
        )
    )

    repos["spec_only_prs"] = (
        repos["total_prs"] - repos["spec_code_prs"]
    )

    repos["co_change_rate_pct"] = (
        100 * repos["spec_code_prs"] / repos["total_prs"]
    )

    return repos.sort_values(
        ["tool", "total_prs", "repo_name"],
        ascending=[True, False, True],
    ).reset_index(drop=True)


def summarize_tools(repos):
    if repos.empty:
        raise ValueError("Repository statistics are empty.")

    rows = []

    for tool, group in repos.groupby("tool"):
        total_prs = int(group["total_prs"].sum())
        total_repos = len(group)
        spec_code = int(group["spec_code_prs"].sum())

        rates = group["co_change_rate_pct"]

        pr_weighted = 100 * spec_code / total_prs
        repo_weighted = rates.mean()

        largest = group.sort_values(
            ["total_prs", "repo_name"],
            ascending=[False, True],
        ).iloc[0]

        shares = group["total_prs"] / total_prs
        hhi = (shares ** 2).sum()

        rows.append({
            "tool": tool,
            "total_prs": total_prs,
            "total_repositories": total_repos,
            "spec_code_prs": spec_code,
            "spec_only_prs": total_prs - spec_code,
            "pr_weighted_rate_pct": pr_weighted,
            "repo_weighted_rate_pct": repo_weighted,
            "weighted_difference_pp": (
                repo_weighted - pr_weighted
            ),
            "median_repo_rate_pct": rates.median(),
            "q1_repo_rate_pct": rates.quantile(0.25),
            "q3_repo_rate_pct": rates.quantile(0.75),
            "std_repo_rate_pct": rates.std(),
            "min_repo_rate_pct": rates.min(),
            "max_repo_rate_pct": rates.max(),
            "median_prs_per_repo": group["total_prs"].median(),
            "max_prs_per_repo": int(largest["total_prs"]),
            "single_pr_repos": int(
                group["total_prs"].eq(1).sum()
            ),
            "repos_with_zero_cochange": int(rates.eq(0).sum()),
            "repos_with_all_cochange": int(rates.eq(100).sum()),
            "largest_repository": largest["repo_name"],
            "largest_repo_share_pct": (
                100 * largest["total_prs"] / total_prs
            ),
            "top_3_repo_share_pct": (
                100 * group["total_prs"].nlargest(3).sum()
                / total_prs
            ),
            "repository_concentration_hhi": hhi,
            "effective_repository_count": 1 / hhi,
        })

    return pd.DataFrame(rows).sort_values(
        "total_prs", ascending=False
    ).reset_index(drop=True)


def analyze(data_dir, results_dir):
    prs = pd.read_parquet(
        data_dir / "pull_requests.parquet"
    )

    classified = classify_tool_prs(prs)
    repos = calculate_repository_statistics(classified)
    summary = summarize_tools(repos)

    results_dir.mkdir(parents=True, exist_ok=True)

    repos.to_csv(
        results_dir / "tool_repository_statistics.csv",
        index=False,
    )

    summary.to_csv(
        results_dir / "tool_repository_summary.csv",
        index=False,
    )

    columns = [
        "tool",
        "total_prs",
        "total_repositories",
        "pr_weighted_rate_pct",
        "repo_weighted_rate_pct",
        "weighted_difference_pp",
        "largest_repo_share_pct",
        "effective_repository_count",
    ]

    print("===== RQ3 REPOSITORY ANALYSIS =====")
    print(f"Eligible tool-PR records: {len(classified)}")
    print(f"Tool-repository pairs: {len(repos)}")
    print(summary[columns].to_string(
        index=False, float_format="%.2f"
    ))
    print(f"\nResults saved to: {results_dir}")

    return repos, summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Analyze repository-level co-change by SDD tool."
    )

    parser.add_argument(
        "--data-dir", type=Path, default=DATA_DIR
    )
    parser.add_argument(
        "--results-dir", type=Path, default=RESULTS_DIR
    )

    args = parser.parse_args()
    analyze(args.data_dir, args.results_dir)
