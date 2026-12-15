import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from sensitivity_analysis import validate_repositories


RESULTS_DIR = Path(__file__).resolve().parent / "results"

DEFAULT_ITERATIONS = 10000
DEFAULT_SEED = 42
PRIMARY_MIN_REPOSITORIES = 50


def bootstrap_tool_difference(
    repos,
    tool_1="openspec",
    tool_2="speckit",
    iterations=DEFAULT_ITERATIONS,
    seed=DEFAULT_SEED,
):
    repos = validate_repositories(repos)

    if tool_1 == tool_2:
        raise ValueError("Tools must be different.")

    if (
        not isinstance(iterations, (int, np.integer))
        or isinstance(iterations, (bool, np.bool_))
        or iterations < 1
    ):
        raise ValueError(
            "Iterations must be a positive integer."
        )

    first = repos.loc[
        repos["tool"].eq(tool_1)
    ].set_index("repo_name")

    second = repos.loc[
        repos["tool"].eq(tool_2)
    ].set_index("repo_name")

    if first.empty or second.empty:
        raise ValueError("Both tools must have repository data.")

    if min(len(first), len(second)) < PRIMARY_MIN_REPOSITORIES:
        raise ValueError(
            "Both tools must have at least "
            f"{PRIMARY_MIN_REPOSITORIES} repositories."
        )

    repository_names = sorted(
        set(first.index) | set(second.index)
    )

    shared_count = len(
        set(first.index) & set(second.index)
    )

    first = first.reindex(repository_names)
    second = second.reindex(repository_names)

    first_present = first["total_prs"].notna().to_numpy()
    second_present = second["total_prs"].notna().to_numpy()

    first_total = (
        first["total_prs"].fillna(0).to_numpy(dtype=float)
    )

    second_total = (
        second["total_prs"].fillna(0).to_numpy(dtype=float)
    )

    first_success = (
        first["spec_code_prs"].fillna(0).to_numpy(dtype=float)
    )

    second_success = (
        second["spec_code_prs"].fillna(0).to_numpy(dtype=float)
    )

    first_rates = np.divide(
        first_success,
        first_total,
        out=np.zeros_like(first_total),
        where=first_total > 0,
    )

    second_rates = np.divide(
        second_success,
        second_total,
        out=np.zeros_like(second_total),
        where=second_total > 0,
    )

    n_repositories = len(repository_names)

    rng = np.random.default_rng(seed)

    sampled = rng.integers(
        0,
        n_repositories,
        size=(iterations, n_repositories),
    )

    first_sample_total = first_total[sampled].sum(axis=1)
    second_sample_total = second_total[sampled].sum(axis=1)

    first_sample_count = first_present[sampled].sum(axis=1)
    second_sample_count = second_present[sampled].sum(axis=1)

    valid = (
        (first_sample_total > 0)
        & (second_sample_total > 0)
        & (first_sample_count > 0)
        & (second_sample_count > 0)
    )

    sampled = sampled[valid]

    if not len(sampled):
        raise ValueError("No valid bootstrap samples.")

    first_pr = (
        first_success[sampled].sum(axis=1)
        / first_sample_total[valid]
    )

    second_pr = (
        second_success[sampled].sum(axis=1)
        / second_sample_total[valid]
    )

    first_repo = (
        first_rates[sampled].sum(axis=1)
        / first_sample_count[valid]
    )

    second_repo = (
        second_rates[sampled].sum(axis=1)
        / second_sample_count[valid]
    )

    pr_difference = 100 * (first_pr - second_pr)

    repo_difference = 100 * (
        first_repo - second_repo
    )

    estimates = [
        (
            "PR-weighted",
            100 * first_success.sum() / first_total.sum(),
            100 * second_success.sum() / second_total.sum(),
            pr_difference,
        ),
        (
            "Repository-weighted",
            100 * first_rates.sum() / first_present.sum(),
            100 * second_rates.sum() / second_present.sum(),
            repo_difference,
        ),
    ]

    rows = []

    for estimator, first_rate, second_rate, differences in estimates:

        lower, upper = np.percentile(
            differences,
            [2.5, 97.5],
        )

        rows.append({
            "tool_1": tool_1,
            "tool_2": tool_2,
            "estimator": estimator,
            "tool_1_repositories": int(first_present.sum()),
            "tool_2_repositories": int(second_present.sum()),
            "shared_repositories": shared_count,
            "union_repositories": n_repositories,
            "tool_1_rate_pct": first_rate,
            "tool_2_rate_pct": second_rate,
            "difference_pp": first_rate - second_rate,
            "ci95_lower_pp": lower,
            "ci95_upper_pp": upper,
            "ci_width_pp": upper - lower,
            "bootstrap_std_pp": differences.std(ddof=1),
            "interval_contains_zero": bool(
                lower <= 0 <= upper
            ),
            "requested_iterations": iterations,
            "valid_iterations": len(differences),
            "seed": seed,
        })

    summary = pd.DataFrame(rows)

    samples = pd.DataFrame({
        "iteration": np.flatnonzero(valid) + 1,
        "pr_weighted_difference_pp": pr_difference,
        "repo_weighted_difference_pp": repo_difference,
    })

    return summary, samples


def analyze(
    results_dir,
    iterations=DEFAULT_ITERATIONS,
    seed=DEFAULT_SEED,
):
    results_dir = Path(results_dir)

    repos = pd.read_csv(
        results_dir / "tool_repository_statistics.csv"
    )

    summary, samples = bootstrap_tool_difference(
        repos,
        iterations=iterations,
        seed=seed,
    )

    summary_path = (
        results_dir / "tool_difference_bootstrap.csv"
    )

    samples_path = (
        results_dir / "tool_difference_bootstrap_samples.csv"
    )

    summary.to_csv(summary_path, index=False)
    samples.to_csv(samples_path, index=False)

    print("\n===== JOINT CLUSTERED TOOL COMPARISON =====")

    print(
        summary[
            [
                "tool_1",
                "tool_2",
                "estimator",
                "tool_1_rate_pct",
                "tool_2_rate_pct",
                "difference_pp",
                "ci95_lower_pp",
                "ci95_upper_pp",
                "interval_contains_zero",
                "valid_iterations",
            ]
        ].round(3).to_string(index=False)
    )

    print(f"\nSaved: {summary_path}")
    print(f"Saved: {samples_path}")

    return summary, samples


def main():
    parser = argparse.ArgumentParser(
        description="RQ3 joint clustered tool comparison"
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
        iterations=args.iterations,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()
