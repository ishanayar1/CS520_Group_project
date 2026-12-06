import argparse
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"

DEFAULT_ITERATIONS = 10000
DEFAULT_SEED = 42
MIN_REPOSITORIES = 20
PRIMARY_REPOSITORIES = 50


def bootstrap_tool(
    repos,
    iterations=DEFAULT_ITERATIONS,
    seed=DEFAULT_SEED,
):
    required = {
        "repo_name",
        "total_prs",
        "spec_code_prs",
    }

    if not required.issubset(repos.columns):
        raise ValueError("Missing repository statistics columns.")

    if len(repos) < 2:
        raise ValueError("At least two repositories are required.")

    if iterations <= 0:
        raise ValueError("Iterations must be positive.")

    if repos["repo_name"].isna().any():
        raise ValueError("Missing repository names.")

    if repos["repo_name"].duplicated().any():
        raise ValueError("Duplicate repositories.")

    repos = repos.sort_values("repo_name")

    totals = repos["total_prs"].to_numpy(dtype=float)
    successes = repos["spec_code_prs"].to_numpy(dtype=float)

    if not np.isfinite(totals).all():
        raise ValueError("Invalid repository PR counts.")

    if not np.isfinite(successes).all():
        raise ValueError("Invalid co-change counts.")

    if (totals <= 0).any():
        raise ValueError("PR counts must be positive.")

    if ((successes < 0) | (successes > totals)).any():
        raise ValueError("Invalid co-change counts.")

    rates = successes / totals

    n_repos = len(repos)
    rng = np.random.default_rng(seed)

    indices = rng.integers(
        0,
        n_repos,
        size=(iterations, n_repos),
    )

    sampled_totals = totals[indices].sum(axis=1)
    sampled_successes = successes[indices].sum(axis=1)

    pr_bootstrap = (
        100 * sampled_successes / sampled_totals
    )

    repo_bootstrap = (
        100 * rates[indices].mean(axis=1)
    )

    estimates = {
        "PR-weighted": (
            100 * successes.sum() / totals.sum(),
            pr_bootstrap,
        ),
        "Repository-weighted": (
            100 * rates.mean(),
            repo_bootstrap,
        ),
    }

    rows = []

    for estimator, (estimate, samples) in estimates.items():
        lower, upper = np.percentile(
            samples, [2.5, 97.5]
        )

        rows.append({
            "estimator": estimator,
            "estimate_pct": estimate,
            "ci95_lower_pct": lower,
            "ci95_upper_pct": upper,
            "ci_width_pp": upper - lower,
        })

    return pd.DataFrame(rows)


def calculate_tool_intervals(
    repos,
    iterations=DEFAULT_ITERATIONS,
    seed=DEFAULT_SEED,
):
    required = {
        "tool",
        "repo_name",
        "total_prs",
        "spec_code_prs",
    }

    if not required.issubset(repos.columns):
        raise ValueError("Missing required columns.")

    if repos.empty:
        raise ValueError("Repository statistics are empty.")

    if repos[list(required)].isna().any().any():
        raise ValueError("Missing repository statistics values.")

    if repos.duplicated(["tool", "repo_name"]).any():
        raise ValueError("Duplicate tool-repository pairs.")

    if iterations <= 0:
        raise ValueError("Iterations must be positive.")

    rows = []

    for tool, group in repos.groupby("tool"):
        n_repos = len(group)
        total_prs = int(group["total_prs"].sum())

        totals = group["total_prs"].to_numpy(dtype=float)
        successes = group["spec_code_prs"].to_numpy(dtype=float)

        if not np.isfinite(totals).all():
            raise ValueError("Invalid repository PR counts.")

        if not np.isfinite(successes).all():
            raise ValueError("Invalid co-change counts.")

        if (totals <= 0).any():
            raise ValueError("PR counts must be positive.")

        if ((successes < 0) | (successes > totals)).any():
            raise ValueError("Invalid co-change counts.")

        if n_repos >= PRIMARY_REPOSITORIES:
            status = "Primary"
        elif n_repos >= MIN_REPOSITORIES:
            status = "Exploratory"
        else:
            status = "Insufficient repositories"

        if n_repos >= MIN_REPOSITORIES:
            intervals = bootstrap_tool(
                group,
                iterations=iterations,
                seed=seed,
            )

            estimates = intervals.to_dict("records")

        else:
            pr_rate = (
                100 * successes.sum() / totals.sum()
            )

            repo_rate = (
                100 * (successes / totals).mean()
            )

            estimates = [
                {
                    "estimator": estimator,
                    "estimate_pct": estimate,
                    "ci95_lower_pct": np.nan,
                    "ci95_upper_pct": np.nan,
                    "ci_width_pp": np.nan,
                }
                for estimator, estimate in [
                    ("PR-weighted", pr_rate),
                    ("Repository-weighted", repo_rate),
                ]
            ]

        for estimate in estimates:
            rows.append({
                "tool": tool,
                "total_prs": total_prs,
                "total_repositories": n_repos,
                "analysis_status": status,
                **estimate,
                "bootstrap_iterations": (
                    iterations
                    if n_repos >= MIN_REPOSITORIES
                    else 0
                ),
                "seed": (
                    seed
                    if n_repos >= MIN_REPOSITORIES
                    else np.nan
                ),
            })

    return pd.DataFrame(rows).sort_values(
        ["total_repositories", "tool", "estimator"],
        ascending=[False, True, True],
    ).reset_index(drop=True)


def analyze(results_dir, iterations, seed):
    repos = pd.read_csv(
        results_dir / "tool_repository_statistics.csv"
    )

    intervals = calculate_tool_intervals(
        repos,
        iterations=iterations,
        seed=seed,
    )

    output = (
        results_dir / "tool_bootstrap_confidence_intervals.csv"
    )

    intervals.to_csv(output, index=False)

    columns = [
        "tool",
        "total_repositories",
        "analysis_status",
        "estimator",
        "estimate_pct",
        "ci95_lower_pct",
        "ci95_upper_pct",
    ]

    print("===== RQ3 CLUSTERED BOOTSTRAP =====")
    print(f"Iterations: {iterations}")
    print(f"Random seed: {seed}")

    print(intervals[columns].to_string(
        index=False,
        float_format="%.2f",
        na_rep="N/A",
    ))

    print(f"\nResults saved to: {output}")

    return intervals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Repository-clustered bootstrap by SDD tool."
    )

    parser.add_argument(
        "--results-dir",
        type=Path,
        default=RESULTS_DIR,
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=DEFAULT_ITERATIONS,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
    )

    args = parser.parse_args()

    analyze(
        args.results_dir,
        args.iterations,
        args.seed,
    )
