
import pandas as pd
import pytest


PR_KEYS = ["repo_name", "pr_number"]


def classify_prs(prs):
    """
    Reproduce our RQ1 classification using a small DataFrame.

    A GitHub PR is counted once, even if it appears under
    multiple SDD tools.

    If any associated tool detects implementation code changes,
    the PR is classified as Spec + Code.
    """
    eligible = prs[prs["n_spec_files"] > 0].copy()

    grouped = eligible.groupby(PR_KEYS, as_index=False)

    unique_prs = grouped.agg(
        touches_code=("touches_code", "max")
    )

    unique_prs["classification"] = unique_prs["touches_code"].map({
        1: "Spec + Code",
        0: "Spec Only",
    })

    return unique_prs


def test_spec_and_code():
    prs = pd.DataFrame([
        {
            "tool": "openspec",
            "repo_name": "example/repo",
            "pr_number": 1,
            "n_spec_files": 2,
            "touches_code": 1,
        }
    ])

    result = classify_prs(prs)

    assert len(result) == 1
    assert result.iloc[0]["classification"] == "Spec + Code"


def test_spec_only():
    prs = pd.DataFrame([
        {
            "tool": "openspec",
            "repo_name": "example/repo",
            "pr_number": 2,
            "n_spec_files": 1,
            "touches_code": 0,
        }
    ])

    result = classify_prs(prs)

    assert len(result) == 1
    assert result.iloc[0]["classification"] == "Spec Only"


def test_pr_without_spec_excluded():
    prs = pd.DataFrame([
        {
            "tool": "openspec",
            "repo_name": "example/repo",
            "pr_number": 3,
            "n_spec_files": 0,
            "touches_code": 1,
        }
    ])

    result = classify_prs(prs)

    assert len(result) == 0


def test_duplicate_pr_counted_once():
    prs = pd.DataFrame([
        {
            "tool": "openspec",
            "repo_name": "example/repo",
            "pr_number": 4,
            "n_spec_files": 1,
            "touches_code": 1,
        },
        {
            "tool": "speckit",
            "repo_name": "example/repo",
            "pr_number": 4,
            "n_spec_files": 1,
            "touches_code": 1,
        },
    ])

    result = classify_prs(prs)

    assert len(result) == 1
    assert result.iloc[0]["classification"] == "Spec + Code"


def test_conflicting_tool_classifications():
    prs = pd.DataFrame([
        {
            "tool": "speckit",
            "repo_name": "example/repo",
            "pr_number": 5,
            "n_spec_files": 1,
            "touches_code": 0,
        },
        {
            "tool": "claude_code",
            "repo_name": "example/repo",
            "pr_number": 5,
            "n_spec_files": 1,
            "touches_code": 1,
        },
    ])

    result = classify_prs(prs)

    assert len(result) == 1
    assert result.iloc[0]["classification"] == "Spec + Code"


def test_different_repositories_same_pr_number():
    prs = pd.DataFrame([
        {
            "tool": "openspec",
            "repo_name": "example/repo1",
            "pr_number": 1,
            "n_spec_files": 1,
            "touches_code": 1,
        },
        {
            "tool": "openspec",
            "repo_name": "example/repo2",
            "pr_number": 1,
            "n_spec_files": 1,
            "touches_code": 0,
        },
    ])

    result = classify_prs(prs)

    assert len(result) == 2


def test_percentages_sum_to_100():
    prs = pd.DataFrame([
        {
            "tool": "openspec",
            "repo_name": "example/repo",
            "pr_number": 1,
            "n_spec_files": 1,
            "touches_code": 1,
        },
        {
            "tool": "openspec",
            "repo_name": "example/repo",
            "pr_number": 2,
            "n_spec_files": 1,
            "touches_code": 0,
        },
    ])

    result = classify_prs(prs)

    percentages = (
        result["classification"]
        .value_counts(normalize=True)
        * 100
    )

    assert percentages.sum() == pytest.approx(100.0)
    assert percentages["Spec + Code"] == pytest.approx(50.0)
    assert percentages["Spec Only"] == pytest.approx(50.0)
