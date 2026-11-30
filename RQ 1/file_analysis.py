"""File-level analysis for RQ1."""

import argparse
from pathlib import Path
from typing import Sequence

import pandas as pd

PR_KEYS = ["repo_name", "pr_number"]
REQUIRED_PR_COLUMNS = [*PR_KEYS, "n_spec_files"]
REQUIRED_FILE_COLUMNS = [
    *PR_KEYS,
    "file_path",
    "is_spec",
    "is_code",
    "is_specdir",
]
COUNT_COLUMNS = ["spec_files", "code_files", "total_files"]
PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "specmine-official" / "data"
RESULTS_DIR = Path(__file__).resolve().parent / "results"
FULL_RESULTS_DIR = Path(__file__).resolve().parent / "results_full"


def _require_columns(
    frame: pd.DataFrame, required: Sequence[str], frame_name: str
) -> None:
    missing = sorted(set(required) - set(frame.columns))
    if missing:
        raise ValueError(f"{frame_name} is missing required columns: {missing}")


def deduplicate_file_records(files: pd.DataFrame) -> pd.DataFrame:
    """Keep one row per PR/file path and preserve positive classifications."""
    _require_columns(files, REQUIRED_FILE_COLUMNS, "File records")
    records = files.copy()
    for column in ("is_spec", "is_code", "is_specdir"):
        records[column] = records[column].fillna(False).astype(bool)
    records["is_code_outside_specdir"] = (
        records["is_code"] & ~records["is_specdir"]
    )
    return records.groupby(
        [*PR_KEYS, "file_path"], as_index=False, dropna=False
    ).agg(
        is_spec=("is_spec", "max"),
        is_code_outside_specdir=("is_code_outside_specdir", "max"),
    )


def select_eligible_prs(prs: pd.DataFrame) -> pd.DataFrame:
    """Select PRs with a visible specification file in the net file listing."""
    _require_columns(prs, REQUIRED_PR_COLUMNS, "Pull requests")
    eligible = prs.loc[prs["n_spec_files"].gt(0)].copy()
    return (
        eligible.groupby(PR_KEYS, as_index=False)
        .agg(n_spec_files=("n_spec_files", "max"))
    )


def calculate_file_counts(
    prs: pd.DataFrame, files: pd.DataFrame
) -> pd.DataFrame:
    """Calculate unique file counts for each eligible specification PR."""
    eligible = select_eligible_prs(prs)
    unique_files = deduplicate_file_records(files)
    file_counts = (
        unique_files.groupby(PR_KEYS, as_index=False)
        .agg(
            spec_files=("is_spec", "sum"),
            code_files=("is_code_outside_specdir", "sum"),
            total_files=("file_path", "nunique"),
        )
    )
    analysis = eligible.merge(
        file_counts, on=PR_KEYS, how="left", indicator=True, validate="one_to_one"
    )
    missing = analysis["_merge"].eq("left_only")
    if missing.any():
        missing_keys = analysis.loc[missing, PR_KEYS].to_dict("records")
        raise ValueError(
            "Eligible PRs have no file-level records: "
            f"{missing_keys[:5]}"
        )
    return analysis.drop(columns="_merge")


def descriptive_statistics(analysis: pd.DataFrame) -> pd.DataFrame:
    """Return descriptive statistics for the file-count measures."""
    missing = sorted(set(COUNT_COLUMNS) - set(analysis.columns))
    if missing:
        raise ValueError(f"Analysis is missing count columns: {missing}")
    return analysis[COUNT_COLUMNS].describe().T


def common_file_change_patterns(analysis: pd.DataFrame) -> pd.Series:
    """Count specification-only and specification-plus-code PRs."""
    code_changed = analysis["code_files"].gt(0)
    return pd.Series(
        {
            "spec_plus_code": int(code_changed.sum()),
            "spec_only": int((~code_changed).sum()),
        },
        name="pr_count",
    )


def distribution_summary(
    analysis: pd.DataFrame, column: str = "code_files"
) -> dict[str, float | int]:
    """Summarize spread and Tukey outliers for a file-count column."""
    if column not in analysis:
        raise ValueError(f"Analysis is missing column: {column}")
    values = analysis[column].dropna()
    if values.empty:
        raise ValueError(f"Analysis column is empty: {column}")
    first_quartile, third_quartile = values.quantile([0.25, 0.75])
    iqr = third_quartile - first_quartile
    upper_fence = third_quartile + 1.5 * iqr
    return {
        "count": int(values.size),
        "mean": float(values.mean()),
        "median": float(values.median()),
        "std": float(values.std()),
        "min": float(values.min()),
        "max": float(values.max()),
        "q1": float(first_quartile),
        "q3": float(third_quartile),
        "iqr": float(iqr),
        "upper_fence": float(upper_fence),
        "outlier_count": int(values.gt(upper_fence).sum()),
        "p95": float(values.quantile(0.95)),
    }


def run_analysis(
    data_dir: Path = DATA_DIR,
    results_dir: Path = RESULTS_DIR,
) -> pd.DataFrame:
    """Run the file-level analysis and write all tabular outputs."""
    prs = pd.read_parquet(data_dir / "pull_requests.parquet")
    files = pd.read_parquet(data_dir / "pr_files.parquet")
    analysis = calculate_file_counts(prs, files)
    results_dir.mkdir(parents=True, exist_ok=True)
    descriptive_statistics(analysis).to_csv(results_dir / "file_statistics.csv")
    analysis.to_csv(results_dir / "pr_file_counts.csv", index=False)
    patterns = common_file_change_patterns(analysis)
    pattern_results = patterns.rename("count").rename_axis("pattern").reset_index()
    total = int(pattern_results["count"].sum())
    pattern_results["percentage"] = (
        pattern_results["count"].mul(100).div(total)
    )
    pattern_results.to_csv(
        results_dir / "file_change_patterns.csv", index=False
    )
    summary = distribution_summary(analysis)
    summary["pearson_correlation"] = float(
        analysis["spec_files"].corr(analysis["code_files"])
    )
    pd.Series(summary, name="value").to_frame().to_csv(
        results_dir / "distribution_summary.csv", index_label="metric"
    )
    print("===== RQ1 FILE-LEVEL RESULTS =====")
    for row in pattern_results.itertuples(index=False):
        print(f"{row.pattern}: {row.count} ({row.percentage:.2f}%)")
    return analysis


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run file-level specification and code co-change analysis."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DATA_DIR,
        help="Directory containing pull_requests.parquet and pr_files.parquet.",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=RESULTS_DIR,
        help="Directory where the existing-dataset results will be saved.",
    )
    parser.add_argument(
        "--full-data-dir",
        type=Path,
        help=(
            "Optional full-dataset directory containing pull_requests.parquet "
            "and pr_files.parquet. When provided, also writes to "
            "results_full/."
        ),
    )
    args = parser.parse_args()

    from visualize import create_visualizations
    from statistical_analysis import run_sensitivity_analysis

    existing_analysis = run_analysis(args.data_dir, args.results_dir)
    create_visualizations(existing_analysis, args.results_dir)

    full_analysis = None
    full_prs = None
    if args.full_data_dir is not None:
        full_analysis = run_analysis(args.full_data_dir, FULL_RESULTS_DIR)
        create_visualizations(full_analysis, FULL_RESULTS_DIR)
        full_prs = pd.read_parquet(
            args.full_data_dir / "pull_requests.parquet"
        )

    existing_prs = pd.read_parquet(args.data_dir / "pull_requests.parquet")
    run_sensitivity_analysis(
        existing_analysis,
        existing_prs,
        args.results_dir,
        full_analysis=full_analysis,
        full_prs=full_prs,
        full_results_dir=FULL_RESULTS_DIR if full_analysis is not None else None,
    )
