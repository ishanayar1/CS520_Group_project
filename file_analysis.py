import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt

DATA_DIR = Path("specmine-official/data")

pr = pd.read_parquet(DATA_DIR / "pull_requests.parquet")

join_keys = ["tool", "repo_name", "pr_number"]

# Check whether the composite PR key is duplicated
duplicates = pr[pr.duplicated(subset=join_keys, keep=False)]
files = pd.read_parquet(DATA_DIR / "pr_files.parquet")

print("Total PR rows:", len(pr))
print("Duplicate composite-key rows:", len(duplicates))

if not duplicates.empty:
    print(duplicates[join_keys].sort_values(join_keys).to_string(index=False))
else:
    print("No duplicate composite PR keys found.")
# 1. Inspect the file-listing status
print("\n--- files_status distribution ---")
print(pr["files_status"].value_counts(dropna=False))

# 2. Check duplicate file records within each PR
print("\n--- Duplicate file records ---")
duplicate_files = files.duplicated(
    subset=join_keys + ["file_path"],
    keep=False
)
print("Duplicate file rows:", duplicate_files.sum())

# 3. Select PRs that touch specification files
eligible_prs = pr[pr["n_spec_files"].gt(0)].copy()
file_pr_keys = files[join_keys].drop_duplicates()

# 4. Identify eligible PRs with no corresponding file records
check = eligible_prs.merge(
    file_pr_keys,
    on=join_keys,
    how="left",
    indicator=True,
    validate="one_to_one"
)

missing_prs = check[check["_merge"] == "left_only"]

print("\n--- Missing file records ---")
print("Eligible PRs:", len(eligible_prs))
print("Eligible PRs with no file records:", len(missing_prs))

if not missing_prs.empty:
    cols = join_keys + [
        "files_status", "n_files", "n_spec_files", "n_code_files"
    ]
    print(missing_prs[cols].head(20).to_string(index=False))
    
# Count files from the file-level table
file_counts = (
    files.groupby(join_keys)
    .agg(
        calculated_total_files=("file_path", "nunique"),
        calculated_spec_files=("is_spec", "sum"),
        calculated_code_files=("is_code", "sum"),
    )
    .reset_index()
)

# Compare against the PR-level table
comparison = pr.merge(
    file_counts,
    on=join_keys,
    how="left",
    validate="one_to_one"
)

for original, calculated in [
    ("n_files", "calculated_total_files"),
    ("n_spec_files", "calculated_spec_files"),
    ("n_code_files", "calculated_code_files"),
]:
    mismatches = comparison[
        comparison[original] != comparison[calculated]
    ]

    print(f"\n--- {original} comparison ---")
    print("Mismatched PRs:", len(mismatches))

    if not mismatches.empty:
        print(
            mismatches[
                join_keys + [original, calculated]
            ].head(10).to_string(index=False)
        )
        
# Inspect PRs with total-file count mismatches
total_mismatches = comparison[
    comparison["n_files"] != comparison["calculated_total_files"]
]

for _, row in total_mismatches.iterrows():
    key_filter = (
        (files["tool"] == row["tool"])
        & (files["repo_name"] == row["repo_name"])
        & (files["pr_number"] == row["pr_number"])
    )

    pr_files = files.loc[key_filter]

    print("\n" + "=" * 70)
    print(
        f"PR: {row['tool']} | {row['repo_name']} "
        f"| #{row['pr_number']}"
    )
    print("Recorded total:", row["n_files"])
    print("Unique file paths:", pr_files["file_path"].nunique())
    print("File rows:", len(pr_files))
    print("Specification files:", pr_files["is_spec"].sum())
    print("Code files:", pr_files["is_code"].sum())
    print("File extensions:")
    print(pr_files["ext"].value_counts(dropna=False).head(10))

RESULTS_DIR = Path("rq1/results")
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

pr = pd.read_parquet(DATA_DIR / "pull_requests.parquet")
files = pd.read_parquet(DATA_DIR / "pr_files.parquet")

join_keys = ["tool", "repo_name", "pr_number"]

# Count files from the file-level table
file_counts = (
    files.groupby(join_keys)
    .agg(
        spec_files=("is_spec", "sum"),
        code_files=("is_code", "sum"),
        total_files=("file_path", "nunique"),
    )
    .reset_index()
)

# Keep PRs that touch specification files
eligible_prs = pr.loc[pr["n_spec_files"] > 0].copy()

analysis = eligible_prs.merge(
    file_counts,
    on=join_keys,
    how="left",
    validate="one_to_one",
)

# Do not silently treat missing file counts as zero
assert analysis["total_files"].notna().all(), (
    "Some eligible PRs have no file-level counts."
)

# 1. Descriptive statistics
count_columns = ["spec_files", "code_files", "total_files"]
statistics = analysis[count_columns].describe().T
statistics.to_csv(RESULTS_DIR / "file_statistics.csv")

print("\n--- Descriptive statistics ---")
print(statistics)

# 2. How often do specification PRs also change code?
code_changed = analysis["code_files"] > 0
n_eligible = len(analysis)
n_code_changed = int(code_changed.sum())

print("\n--- Specification and code co-changes ---")
print("Eligible specification PRs:", n_eligible)
print("PRs with code changes:", n_code_changed)
print("PRs without code changes:", n_eligible - n_code_changed)
print(
    "Percentage with code changes:",
    round(100 * n_code_changed / n_eligible, 2),
    "%",
)

# 3. Relationship between specification and code file counts
correlation = analysis["spec_files"].corr(analysis["code_files"])
print("\nPearson correlation:", round(correlation, 4))

# 4. Histogram: code files per specification-changing PR
plt.figure(figsize=(8, 5))
plt.hist(analysis["code_files"], bins=30, edgecolor="black")
plt.xlabel("Number of code files")
plt.ylabel("Number of PRs")
plt.title("Code-file distribution in specification-changing PRs")
plt.tight_layout()
plt.savefig(RESULTS_DIR / "file_distribution.png", dpi=200)
plt.close()

# 5. Scatter plot: specification files vs. code files
plt.figure(figsize=(8, 5))
plt.scatter(
    analysis["spec_files"],
    analysis["code_files"],
    alpha=0.4,
)
plt.xlabel("Number of specification files")
plt.ylabel("Number of code files")
plt.title("Specification-file count vs. code-file count")
plt.tight_layout()
plt.savefig(RESULTS_DIR / "spec_vs_code.png", dpi=200)
plt.close()

# 6. Save PR-level counts for reproducibility
analysis.to_csv(RESULTS_DIR / "pr_file_counts.csv", index=False)

print("\nSaved results to:", RESULTS_DIR)