
from pathlib import Path

import pandas as pd


DATA_DIR = Path.home() / "Desktop/specmine-official/data"

PR_KEYS = ["tool", "repo_name", "pr_number"]
GITHUB_PR_KEYS = ["repo_name", "pr_number"]


def main():
    # Load the curated SpecMine dataset
    prs = pd.read_parquet(DATA_DIR / "pull_requests.parquet")
    files = pd.read_parquet(DATA_DIR / "pr_files.parquet")

    print("===== DATASET OVERVIEW =====")
    print(f"PR records: {len(prs):,}")
    print(f"File records: {len(files):,}")

    print("\n===== PR IDENTIFIERS =====")
    print(
        "Duplicate tool/repo/PR records:",
        prs.duplicated(PR_KEYS).sum()
    )

    print(
        "Unique GitHub PRs:",
        prs[GITHUB_PR_KEYS].drop_duplicates().shape[0]
    )

    print(
        "PRs associated with multiple tools:",
        (
            prs.groupby(GITHUB_PR_KEYS)["tool"]
            .nunique()
            .gt(1)
            .sum()
        )
    )

    print("\n===== DATA QUALITY =====")
    print("File collection statuses:")
    print(prs["files_status"].value_counts(dropna=False))

    print("\nMissing classification values:")
    print(
        prs[
            ["n_spec_files", "n_code_outside", "touches_code"]
        ].isna().sum()
    )

    print("\n===== SPECIFICATION CHANGES =====")
    eligible = prs[prs["n_spec_files"] > 0].copy()

    print(f"Eligible PR records: {len(eligible):,}")
    print(
        "Records without spec changes:",
        (prs["n_spec_files"] == 0).sum()
    )

    print(
        "Unique eligible GitHub PRs:",
        eligible[GITHUB_PR_KEYS].drop_duplicates().shape[0]
    )

    print("\n===== CODE CHANGE VALIDATION =====")
    disagreements = (
        (prs["n_code_outside"] > 0)
        != (prs["touches_code"] == 1)
    ).sum()

    print("Code indicator disagreements:", disagreements)

    print("\n===== FILE-LEVEL LABELS =====")
    print("Specification file records:", (files["is_spec"] == 1).sum())

    implementation_files = (
        (files["is_code"] == 1)
        & (files["is_specdir"] == 0)
    )

    print(
        "Implementation file records:",
        implementation_files.sum()
    )

    print("\n===== TOOL DISTRIBUTION =====")
    print(eligible["tool"].value_counts())

    print("\nDataset exploration complete.")


if __name__ == "__main__":
    main()
