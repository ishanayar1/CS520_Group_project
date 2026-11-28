
import argparse
from pathlib import Path

import pandas as pd


DATA_DIR = Path.home() / "Desktop/specmine-official/data"
RESULTS_DIR = Path(__file__).resolve().parent / "results"

PR_KEYS = ["repo_name", "pr_number"]


def analyze_prs(data_dir=DATA_DIR, results_dir=RESULTS_DIR):
    prs = pd.read_parquet(data_dir / "pull_requests.parquet")

    eligible = prs[prs["n_spec_files"] > 0].copy()

    # A GitHub PR can appear under multiple SDD tools.
    # Aggregate classifications across its tool-specific records.
    grouped = eligible.groupby(PR_KEYS, as_index=False)

    unique_prs = grouped.agg(
        n_tools=("tool", "nunique"),
        tools=("tool", lambda x: ",".join(sorted(set(x)))),
        touches_code=("touches_code", "max"),
        n_spec_files=("n_spec_files", "max"),
        n_code_files=("n_code_files", "max"),
        n_code_outside=("n_code_outside", "max"),
    )

    # Identify PRs with conflicting tool-specific classifications.
    conflicts = (
        eligible.groupby(PR_KEYS)["touches_code"]
        .nunique()
        .gt(1)
    )

    unique_prs["classification_conflict"] = (
        unique_prs.set_index(PR_KEYS).index.isin(
            conflicts[conflicts].index
        )
    )

    unique_prs["classification"] = unique_prs["touches_code"].map({
        1: "Spec + Code",
        0: "Spec Only",
    })

    if unique_prs["classification"].isna().any():
        raise ValueError("Unexpected code-change indicator.")

    counts = unique_prs["classification"].value_counts()

    total = len(unique_prs)
    spec_code = int(counts.get("Spec + Code", 0))
    spec_only = int(counts.get("Spec Only", 0))

    summary = pd.DataFrame([
        {
            "classification": "Spec + Code",
            "count": spec_code,
            "percentage": 100 * spec_code / total,
        },
        {
            "classification": "Spec Only",
            "count": spec_only,
            "percentage": 100 * spec_only / total,
        },
    ])

    results_dir.mkdir(parents=True, exist_ok=True)

    unique_prs.to_csv(
        results_dir / "classified_prs.csv",
        index=False,
    )

    summary.to_csv(
        results_dir / "summary_statistics.csv",
        index=False,
    )

    print("===== RQ1 RESULTS =====")
    print(f"Eligible tool-associated PR records: {len(eligible):,}")
    print(f"Unique eligible GitHub PRs: {total:,}")
    print(f"Cross-tool classification conflicts: {conflicts.sum()}")

    print("\nClassification summary:")
    print(summary.to_string(index=False, float_format="%.2f"))

    print("\nResults saved to:")
    print(results_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Classify specification-changing PRs."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DATA_DIR,
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=RESULTS_DIR,
    )
    args = parser.parse_args()

    analyze_prs(args.data_dir, args.results_dir)
