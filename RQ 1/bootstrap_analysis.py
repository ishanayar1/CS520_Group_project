"""Repository-clustered bootstrap confidence intervals for RQ1."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent

DEFAULT_ITERATIONS = 10000
DEFAULT_SEED = 42


def bootstrap_confidence_intervals(
    repos,
    iterations=DEFAULT_ITERATIONS,
    seed=DEFAULT_SEED,
):
    if len(repos) < 2:
        raise ValueError("At least two repositories required.")

    if iterations < 2:
        raise ValueError("At least two iterations required.")

    totals = repos["total_prs"].to_numpy(dtype=float)
    successes = repos["spec_code"].to_numpy(dtype=float)

    if not np.isfinite(totals).all():
        raise ValueError("Invalid PR counts.")

    if not np.isfinite(successes).all():
        raise ValueError("Invalid co-change counts.")

    if np.any(totals <= 0):
        raise ValueError("Repository PR counts must be positive.")

    if np.any(successes < 0) or np.any(successes > totals):
        raise ValueError("Invalid co-change counts.")

    if repos["repo_name"].duplicated().any():
        raise ValueError("Duplicate repositories detected.")

    rates = successes / totals

    rng = np.random.default_rng(seed)

    n_repos = len(repos)

    pr_weighted_samples = np.empty(iterations)
    repo_weighted_samples = np.empty(iterations)

    for i in range(iterations):
        sampled = rng.integers(
            0, n_repos, size=n_repos
        )

        pr_weighted_samples[i] = (
            100 * successes[sampled].sum()
            / totals[sampled].sum()
        )

        repo_weighted_samples[i] = (
            100 * rates[sampled].mean()
        )

    rows = []

    estimators = [
        (
            "PR-weighted",
            100 * successes.sum() / totals.sum(),
            pr_weighted_samples,
        ),
        (
            "Repository-weighted",
            100 * rates.mean(),
            repo_weighted_samples,
        ),
    ]

    for name, estimate, samples in estimators:
        lower, upper = np.percentile(
            samples, [2.5, 97.5]
        )

        rows.append({
            "estimator": name,
            "estimate_pct": estimate,
            "ci_95_lower": lower,
            "ci_95_upper": upper,
            "ci_width_pp": upper - lower,
            "bootstrap_std_pp": samples.std(ddof=1),
            "n_repositories": n_repos,
            "n_prs": int(totals.sum()),
            "iterations": iterations,
            "seed": seed,
        })

    return pd.DataFrame(rows)


def main(results_dir, iterations, seed):
    repos = pd.read_csv(
        results_dir / "repository_statistics.csv"
    )

    summary = bootstrap_confidence_intervals(
        repos,
        iterations=iterations,
        seed=seed,
    )

    output = results_dir / "bootstrap_confidence_intervals.csv"

    summary.to_csv(output, index=False)

    print("===== CLUSTERED BOOTSTRAP RESULTS =====")

    print(summary.to_string(
        index=False,
        float_format="%.4f",
    ))

    print("\nResults saved to:", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Repository-clustered bootstrap analysis."
    )

    parser.add_argument(
        "--results-dir",
        type=Path,
        default=BASE_DIR / "results_full",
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

    main(
        args.results_dir,
        args.iterations,
        args.seed,
    )
