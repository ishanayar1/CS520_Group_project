import pandas as pd
import pytest

from file_analysis import (
    calculate_file_counts,
    common_file_change_patterns,
    deduplicate_file_records,
    distribution_summary,
    run_analysis,
)
from statistical_analysis import run_sensitivity_analysis


def _prs() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "tool": ["tool", "tool", "tool"],
            "repo_name": ["repo"] * 3,
            "pr_number": [1, 2, 3],
            "n_spec_files": [1, 1, 0],
        }
    )


def _files() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "tool": ["tool"] * 5,
            "repo_name": ["repo"] * 5,
            "pr_number": [1, 1, 1, 2, 2],
            "file_path": ["spec.md", "spec.md", "src/a.py", "spec.md", "spec.md"],
            "is_spec": [1, 1, 0, 1, 1],
            "is_code": [0, 0, 1, 0, 0],
            "is_specdir": [1, 1, 0, 1, 1],
        }
    )


def test_duplicate_paths_count_once():
    unique = deduplicate_file_records(_files())
    assert len(unique) == 3
    result = calculate_file_counts(_prs(), _files())
    row = result.loc[result["pr_number"].eq(1)].iloc[0]
    assert row[["spec_files", "code_files", "total_files"]].tolist() == [1, 1, 2]


def test_same_github_pr_across_tools_is_counted_once():
    prs = pd.concat(
        [
            _prs().iloc[[0]].assign(tool="tool-a"),
            _prs().iloc[[0]].assign(tool="tool-b"),
        ],
        ignore_index=True,
    )
    files = pd.concat(
        [
            _files().iloc[[0]].assign(tool="tool-a"),
            _files().iloc[[0]].assign(tool="tool-b"),
        ],
        ignore_index=True,
    )
    result = calculate_file_counts(prs, files)
    assert len(result) == 1
    assert result.iloc[0][["spec_files", "code_files", "total_files"]].tolist() == [1, 0, 1]


def test_ineligible_prs_are_excluded():
    assert calculate_file_counts(_prs(), _files())["pr_number"].tolist() == [1, 2]


def test_code_inside_spec_directory_is_excluded():
    files = pd.DataFrame(
        {
            "repo_name": ["repo"] * 3,
            "pr_number": [1, 1, 1],
            "file_path": ["spec.md", ".specify/tool.py", "src/app.py"],
            "is_spec": [1, 0, 0],
            "is_code": [0, 1, 1],
            "is_specdir": [1, 1, 0],
        }
    )
    prs = pd.DataFrame(
        {
            "repo_name": ["repo"],
            "pr_number": [1],
            "n_spec_files": [1],
        }
    )

    row = calculate_file_counts(prs, files).iloc[0]
    assert row[["spec_files", "code_files", "total_files"]].tolist() == [1, 1, 3]


def test_missing_file_records_are_explicit():
    files = _files().loc[lambda frame: frame["pr_number"].eq(1)]
    with pytest.raises(ValueError, match="no file-level records"):
        calculate_file_counts(_prs(), files)


def test_patterns_and_outliers_are_reported():
    analysis = pd.DataFrame({"spec_files": [1, 1, 1, 2], "code_files": [0, 2, 3, 100]})
    assert common_file_change_patterns(analysis).to_dict() == {
        "spec_plus_code": 3,
        "spec_only": 1,
    }
    summary = distribution_summary(analysis)
    assert summary["outlier_count"] == 1
    assert summary["median"] == 2.5


def test_run_analysis_writes_to_requested_results_directory(tmp_path):
    data_dir = tmp_path / "data"
    results_dir = tmp_path / "results"
    data_dir.mkdir()
    _prs().to_parquet(data_dir / "pull_requests.parquet", index=False)
    _files().to_parquet(data_dir / "pr_files.parquet", index=False)

    analysis = run_analysis(data_dir, results_dir)

    assert len(analysis) == 2
    assert {
        "distribution_summary.csv",
        "file_change_patterns.csv",
        "file_statistics.csv",
        "pr_file_counts.csv",
    }.issubset({path.name for path in results_dir.iterdir()})


def test_sensitivity_analysis_writes_curated_and_full_cohorts(tmp_path):
    prs = pd.DataFrame({
        "repo_name": [f"repo-{i % 4}" for i in range(48)],
        "pr_number": list(range(48)),
        "n_spec_files": [i % 12 + 1 for i in range(48)],
        "touches_code": [int(i % 5 in (0, 1, 3)) for i in range(48)],
    })
    counts = pd.DataFrame({
        "repo_name": prs["repo_name"],
        "pr_number": prs["pr_number"],
        "n_spec_files": prs["n_spec_files"],
        "spec_files": prs["n_spec_files"],
        "code_files": [int(value) for value in prs["touches_code"]],
        "total_files": prs["n_spec_files"] + prs["touches_code"],
    })
    curated = counts.iloc[:36].copy()
    full_results_dir = tmp_path / "results_full"

    run_sensitivity_analysis(
        curated,
        prs.iloc[:36],
        tmp_path / "results",
        full_analysis=counts,
        full_prs=prs,
        full_results_dir=full_results_dir,
    )

    curated_models = pd.read_csv(tmp_path / "results/logistic_regression.csv")
    full_models = pd.read_csv(full_results_dir / "logistic_regression.csv")
    rate_table = pd.read_csv(full_results_dir / "spec_count_sensitivity.csv")
    assert len(curated_models) == 5
    assert set(full_models["dataset"]) == {"Curated", "Additional PRs", "Full"}
    assert len(full_models) == 15
    assert {"dataset", "spec_file_bin", "spec_plus_code_pct"}.issubset(
        rate_table.columns
    )
    assert set(curated_models["standard_errors"]) == {
        "nonrobust",
        "cluster",
    }
