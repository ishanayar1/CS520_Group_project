"""Tests for RQ1 repository statistics and clustered bootstrap."""

import numpy as np
import pandas as pd
import pytest

from repository_analysis import (
    calculate_repository_statistics,
    summarize_repositories,
)

from bootstrap_analysis import (
    bootstrap_confidence_intervals,
)


@pytest.fixture
def sample_prs():
    return pd.DataFrame({
        "repo_name": ["A", "A", "A", "B", "C", "C"],
        "pr_number": [1, 2, 3, 1, 1, 2],
        "classification": [
            "Spec + Code",
            "Spec + Code",
            "Spec Only",
            "Spec Only",
            "Spec + Code",
            "Spec + Code",
        ],
    })


@pytest.fixture
def sample_repos(sample_prs):
    return calculate_repository_statistics(sample_prs)


def test_repository_aggregation(sample_repos):
    repos = sample_repos.set_index("repo_name")

    assert len(repos) == 3

    assert repos.loc["A", "total_prs"] == 3
    assert repos.loc["A", "spec_code"] == 2
    assert repos.loc["A", "spec_only"] == 1

    assert repos.loc["B", "co_change_rate"] == 0
    assert repos.loc["C", "co_change_rate"] == 100

    assert repos["total_prs"].sum() == 6
    assert repos["spec_code"].sum() == 4


def test_weighted_rates(sample_repos):
    summary = summarize_repositories(sample_repos)
    metrics = summary.set_index("metric")["value"]

    expected_pr_rate = 100 * 4 / 6
    expected_repo_rate = 100 * (2 / 3 + 0 + 1) / 3

    assert metrics["pr_weighted_rate"] == pytest.approx(
        expected_pr_rate
    )

    assert metrics["repo_weighted_rate"] == pytest.approx(
        expected_repo_rate
    )


def test_repository_quantiles(sample_repos):
    summary = summarize_repositories(sample_repos)
    metrics = summary.set_index("metric")["value"]

    assert metrics["median_repo_rate"] == pytest.approx(
        200 / 3
    )

    assert metrics["q1_repo_rate"] == pytest.approx(
        100 / 3
    )

    assert metrics["q3_repo_rate"] == pytest.approx(
        250 / 3
    )

    assert metrics["iqr_repo_rate"] == pytest.approx(50)

    assert metrics["repos_with_zero_cochange"] == 1
    assert metrics["repos_with_all_cochange"] == 1
    assert metrics["repos_with_one_pr"] == 1


def test_duplicate_pr_rejected(sample_prs):
    duplicated = pd.concat([
        sample_prs,
        sample_prs.iloc[[0]],
    ])

    with pytest.raises(ValueError, match="Duplicate"):
        calculate_repository_statistics(duplicated)


def test_missing_values_rejected(sample_prs):
    invalid = sample_prs.copy()
    invalid.loc[0, "repo_name"] = None

    with pytest.raises(ValueError, match="Missing"):
        calculate_repository_statistics(invalid)


def test_invalid_classification_rejected(sample_prs):
    invalid = sample_prs.copy()
    invalid.loc[0, "classification"] = "Unknown"

    with pytest.raises(ValueError, match="Invalid"):
        calculate_repository_statistics(invalid)


def test_empty_dataset_rejected(sample_prs):
    with pytest.raises(ValueError, match="No eligible"):
        calculate_repository_statistics(
            sample_prs.iloc[0:0]
        )


def test_bootstrap_reproducibility(sample_repos):
    first = bootstrap_confidence_intervals(
        sample_repos, iterations=1000, seed=42
    )

    second = bootstrap_confidence_intervals(
        sample_repos, iterations=1000, seed=42
    )

    pd.testing.assert_frame_equal(first, second)


@pytest.mark.parametrize("positive", [True, False])
def test_constant_bootstrap_rates(sample_repos, positive):
    repos = sample_repos.copy()

    repos["spec_code"] = (
        repos["total_prs"] if positive else 0
    )

    expected = 100 if positive else 0

    result = bootstrap_confidence_intervals(
        repos, iterations=1000, seed=42
    )

    for column in [
        "estimate_pct",
        "ci_95_lower",
        "ci_95_upper",
    ]:
        assert np.allclose(result[column], expected)

    assert np.allclose(result["ci_width_pp"], 0)


def test_mixed_bootstrap_estimates(sample_repos):
    result = bootstrap_confidence_intervals(
        sample_repos, iterations=1000, seed=42
    ).set_index("estimator")

    assert result.loc[
        "PR-weighted", "estimate_pct"
    ] == pytest.approx(100 * 4 / 6)

    assert result.loc[
        "Repository-weighted", "estimate_pct"
    ] == pytest.approx(100 * (2 / 3 + 1) / 3)

    assert result["ci_95_lower"].ge(0).all()
    assert result["ci_95_upper"].le(100).all()

    assert (
        result["ci_95_lower"] <= result["ci_95_upper"]
    ).all()

    assert result["n_repositories"].eq(3).all()
    assert result["n_prs"].eq(6).all()


def test_bootstrap_equal_repository_sizes():
    repos = pd.DataFrame({
        "repo_name": ["A", "B", "C"],
        "total_prs": [10, 10, 10],
        "spec_code": [2, 5, 9],
    })

    result = bootstrap_confidence_intervals(
        repos, iterations=1000, seed=42
    )

    for column in [
        "estimate_pct",
        "ci_95_lower",
        "ci_95_upper",
        "bootstrap_std_pp",
    ]:
        assert result.iloc[0][column] == pytest.approx(
            result.iloc[1][column]
        )


@pytest.mark.parametrize("iterations", [0, 1, -1])
def test_invalid_iterations(sample_repos, iterations):
    with pytest.raises(ValueError):
        bootstrap_confidence_intervals(
            sample_repos, iterations=iterations
        )


def test_single_repository_rejected(sample_repos):
    with pytest.raises(ValueError):
        bootstrap_confidence_intervals(
            sample_repos.iloc[[0]]
        )


def test_invalid_success_counts(sample_repos):
    invalid = sample_repos.copy()

    invalid.loc[0, "spec_code"] = (
        invalid.loc[0, "total_prs"] + 1
    )

    with pytest.raises(ValueError):
        bootstrap_confidence_intervals(invalid)


def test_zero_pr_counts_rejected(sample_repos):
    invalid = sample_repos.copy()
    invalid.loc[0, "total_prs"] = 0

    with pytest.raises(ValueError):
        bootstrap_confidence_intervals(invalid)


def test_duplicate_repositories_rejected(sample_repos):
    duplicated = pd.concat([
        sample_repos,
        sample_repos.iloc[[0]],
    ])

    with pytest.raises(ValueError, match="Duplicate"):
        bootstrap_confidence_intervals(duplicated)
