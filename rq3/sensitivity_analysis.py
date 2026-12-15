import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd


RESULTS_DIR = Path(__file__).resolve().parent / "results"

ACTIVITY_THRESHOLDS = (1, 2, 5, 10, 20)

REQUIRED_COLUMNS = {
    "tool",
    "repo_name",
    "total_prs",
    "spec_code_prs",
}


def validate_repositories(repos):
    missing = REQUIRED_COLUMNS - set(repos.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    if repos.empty:
        raise ValueError("Repository data is empty.")

    repos = repos.copy()

    if repos[list(REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("Missing repository data.")

    for column in ["tool", "repo_name"]:
        if repos[column].astype(str).str.strip().eq("").any():
            raise ValueError(f"Empty {column} value.")

    if repos.duplicated(["tool", "repo_name"]).any():
        raise ValueError("Duplicate tool-repository pairs.")

    for column in ["total_prs", "spec_code_prs"]:
        repos[column] = pd.to_numeric(
            repos[column], errors="raise"
        )

        values = repos[column].to_numpy(dtype=float)

        if not np.isfinite(values).all():
            raise ValueError(f"Invalid values in {column}.")

        if not np.equal(values, np.floor(values)).all():
            raise ValueError(f"Non-integer counts in {column}.")

    if repos["total_prs"].le(0).any():
        raise ValueError("Repository PR counts must be positive.")

    if (
        repos["spec_code_prs"].lt(0)
        | repos["spec_code_prs"].gt(repos["total_prs"])
    ).any():
        raise ValueError("Invalid co-change counts.")

    repos["co_change_rate_pct"] = (
        100 * repos["spec_code_prs"] / repos["total_prs"]
    )

    return repos.sort_values(
        ["tool", "total_prs", "repo_name"],
        ascending=[True, False, True],
    ).reset_index(drop=True)


def calculate_rates(repos):
    total_prs = int(repos["total_prs"].sum())
    spec_code = int(repos["spec_code_prs"].sum())

    return {
        "repositories": len(repos),
        "total_prs": total_prs,
        "spec_code_prs": spec_code,
        "spec_only_prs": total_prs - spec_code,
        "pr_weighted_rate_pct": (
            100 * spec_code / total_prs
            if total_prs else np.nan
        ),
        "repo_weighted_rate_pct": (
            repos["co_change_rate_pct"].mean()
            if len(repos) else np.nan
        ),
    }


def compare_subset(baseline, subset):
    original = calculate_rates(baseline)
    retained = calculate_rates(subset)

    return {
        **retained,
        "removed_repositories": (
            original["repositories"]
            - retained["repositories"]
        ),
        "removed_prs": (
            original["total_prs"]
            - retained["total_prs"]
        ),
        "retained_repository_pct": (
            100 * retained["repositories"]
            / original["repositories"]
        ),
        "retained_pr_pct": (
            100 * retained["total_prs"]
            / original["total_prs"]
        ),
        "baseline_pr_weighted_pct": (
            original["pr_weighted_rate_pct"]
        ),
        "baseline_repo_weighted_pct": (
            original["repo_weighted_rate_pct"]
        ),
        "pr_weighted_change_pp": (
            retained["pr_weighted_rate_pct"]
            - original["pr_weighted_rate_pct"]
        ),
        "repo_weighted_change_pp": (
            retained["repo_weighted_rate_pct"]
            - original["repo_weighted_rate_pct"]
        ),
        "status": (
            "Available" if len(subset)
            else "No repositories remaining"
        ),
    }


def leave_one_repository_out(repos):
    repos = validate_repositories(repos)
    rows = []

    for tool, group in repos.groupby("tool", sort=True):

        for index, repository in group.iterrows():

            remaining = group.drop(index=index)

            rows.append({
                "tool": tool,
                "excluded_repository": repository["repo_name"],
                "excluded_repository_prs": int(
                    repository["total_prs"]
                ),
                "excluded_repository_rate_pct": (
                    repository["co_change_rate_pct"]
                ),
                **compare_subset(group, remaining),
            })

    return pd.DataFrame(rows)


def summarize_leave_one_out(results):
    rows = []

    estimators = [
        (
            "PR-weighted",
            "pr_weighted_rate_pct",
            "pr_weighted_change_pp",
        ),
        (
            "Repository-weighted",
            "repo_weighted_rate_pct",
            "repo_weighted_change_pp",
        ),
    ]

    for tool, group in results.groupby("tool", sort=True):

        valid = group.loc[
            group["status"].eq("Available")
        ]

        for estimator, rate_column, change_column in estimators:

            row = {
                "tool": tool,
                "estimator": estimator,
                "repositories": len(group),
                "valid_exclusions": len(valid),
            }

            if valid.empty:
                rows.append({
                    **row,
                    "minimum_rate_pct": np.nan,
                    "maximum_rate_pct": np.nan,
                    "rate_range_pp": np.nan,
                    "maximum_absolute_change_pp": np.nan,
                    "most_influential_repository": None,
                    "influential_repository_prs": np.nan,
                    "influential_repository_rate_pct": np.nan,
                    "signed_change_pp": np.nan,
                    "status": "Insufficient repositories",
                })
                continue

            ranked = (
                valid.assign(
                    absolute_change=valid[change_column].abs()
                )
                .sort_values(
                    ["absolute_change", "excluded_repository"],
                    ascending=[False, True],
                )
            )

            influential = ranked.iloc[0]

            minimum = valid[rate_column].min()
            maximum = valid[rate_column].max()

            rows.append({
                **row,
                "minimum_rate_pct": minimum,
                "maximum_rate_pct": maximum,
                "rate_range_pp": maximum - minimum,
                "maximum_absolute_change_pp": (
                    influential["absolute_change"]
                ),
                "most_influential_repository": (
                    influential["excluded_repository"]
                ),
                "influential_repository_prs": (
                    influential["excluded_repository_prs"]
                ),
                "influential_repository_rate_pct": (
                    influential["excluded_repository_rate_pct"]
                ),
                "signed_change_pp": (
                    influential[change_column]
                ),
                "status": "Available",
            })

    return pd.DataFrame(rows)


def dominant_repository_exclusion(repos):
    repos = validate_repositories(repos)
    rows = []

    for tool, group in repos.groupby("tool", sort=True):

        scenarios = [
            ("Baseline", 0),
            ("Largest 1", 1),
            ("Largest 3", 3),
            ("Largest 5", 5),
            (
                "Largest 10%",
                math.ceil(0.10 * len(group)),
            ),
        ]

        for scenario, requested in scenarios:

            removed_count = min(requested, len(group))

            removed = group.iloc[:removed_count]
            remaining = group.iloc[removed_count:]

            rows.append({
                "tool": tool,
                "scenario": scenario,
                "requested_exclusions": requested,
                "excluded_repositories": "; ".join(
                    removed["repo_name"]
                ),
                **compare_subset(group, remaining),
            })

    return pd.DataFrame(rows)


def minimum_activity_sensitivity(
    repos,
    thresholds=ACTIVITY_THRESHOLDS,
):
    repos = validate_repositories(repos)
    rows = []

    thresholds = tuple(thresholds)

    if not thresholds or any(
        not isinstance(value, (int, np.integer))
        or isinstance(value, (bool, np.bool_))
        or value < 1
        for value in thresholds
    ):
        raise ValueError(
            "Activity thresholds must be positive integers."
        )

    for tool, group in repos.groupby("tool", sort=True):

        for threshold in sorted(set(thresholds)):

            remaining = group.loc[
                group["total_prs"].ge(threshold)
            ]

            rows.append({
                "tool": tool,
                "minimum_prs": threshold,
                **compare_subset(group, remaining),
            })

    return pd.DataFrame(rows)


def analyze(results_dir):
    results_dir = Path(results_dir)

    repos = pd.read_csv(
        results_dir / "tool_repository_statistics.csv"
    )

    leave_one_out = leave_one_repository_out(repos)

    influence_summary = summarize_leave_one_out(
        leave_one_out
    )

    dominant = dominant_repository_exclusion(repos)

    activity = minimum_activity_sensitivity(repos)

    outputs = {
        "leave_one_repository_out.csv": leave_one_out,
        "repository_influence_summary.csv": influence_summary,
        "dominant_repository_exclusion.csv": dominant,
        "minimum_activity_sensitivity.csv": activity,
    }

    for filename, frame in outputs.items():
        path = results_dir / filename
        frame.to_csv(path, index=False)
        print(f"Saved: {path}")

    print("\n===== REPOSITORY INFLUENCE =====")

    print(
        influence_summary[
            [
                "tool",
                "estimator",
                "most_influential_repository",
                "maximum_absolute_change_pp",
                "signed_change_pp",
            ]
        ].round(2).to_string(index=False)
    )

    primary_tools = ["openspec", "speckit"]

    print("\n===== DOMINANT REPOSITORY EXCLUSION =====")

    print(
        dominant.loc[
            dominant["tool"].isin(primary_tools),
            [
                "tool",
                "scenario",
                "repositories",
                "total_prs",
                "pr_weighted_rate_pct",
                "repo_weighted_rate_pct",
                "pr_weighted_change_pp",
                "repo_weighted_change_pp",
            ],
        ].round(2).to_string(index=False)
    )

    print("\n===== MINIMUM ACTIVITY SENSITIVITY =====")

    print(
        activity.loc[
            activity["tool"].isin(primary_tools),
            [
                "tool",
                "minimum_prs",
                "repositories",
                "total_prs",
                "pr_weighted_rate_pct",
                "repo_weighted_rate_pct",
                "pr_weighted_change_pp",
                "repo_weighted_change_pp",
            ],
        ].round(2).to_string(index=False)
    )

    return outputs


def main():
    parser = argparse.ArgumentParser(
        description="RQ3 repository sensitivity analysis"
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
