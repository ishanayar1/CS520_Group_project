import pandas as pd
from pathlib import Path

Path("results").mkdir(exist_ok=True)

refs = pd.read_parquet("../../specmine-official/data/openspec_code_refs.parquet")
trees = pd.read_parquet("../../specmine-official/data/repo_trees.parquet")

print("=== REPOSITORY TREE DATASET ===")
print("Rows:", len(trees))
print("Columns:", trees.columns.tolist())
print("\nSample:")
print(trees.head(5).to_string(index=False))

print("\n=== MISSING VALUES ===")
print(trees.isna().sum().to_string())

print("\n=== REFERENCE REPOSITORY COVERAGE ===")
print("Repositories in references:", refs["repo_name"].nunique())

if "repo_name" in trees.columns:
    print("Repositories in trees:", trees["repo_name"].nunique())

    missing_repos = (
        set(refs["repo_name"].dropna())
        - set(trees["repo_name"].dropna())
    )

    print("Reference repositories missing tree metadata:", len(missing_repos))
    print("Examples:", sorted(missing_repos)[:10])

print("\n=== POSSIBLE COMPLETENESS COLUMNS ===")
print([
    col for col in trees.columns
    if any(word in col.lower() for word in
           ["complete", "truncat", "status", "file_count"])
])
print("\n=== TREE COMPLETENESS ===")

print("Status counts:")
print(trees["status"].value_counts(dropna=False))

print("\nTruncation counts:")
print(trees["truncated"].value_counts(dropna=False))

truncated_trees = trees[trees["truncated"] == 1]

print("\nTruncated repositories:")
print(
    truncated_trees[
        ["repo_name", "n_entries", "status"]
    ].to_string(index=False)
)

# Identify RQ2 references from truncated repositories
truncated_repos = set(truncated_trees["repo_name"])

affected = refs[
    refs["repo_name"].isin(truncated_repos)
]

print("\n=== IMPACT ON RQ2 ===")
print("References from truncated repositories:", len(affected))

print("\nExistence labels:")
print(
    affected["exists_at_anchor"].value_counts(dropna=False)
)

print("\nTask completion status:")
print(
    affected["task_done"].value_counts(dropna=False)
)

# Compare results with truncated repositories excluded
non_truncated = refs[
    ~refs["repo_name"].isin(truncated_repos)
]

print("\n=== EXISTENCE RATES EXCLUDING TRUNCATED REPOSITORIES ===")

known = non_truncated[
    non_truncated["exists_at_anchor"].isin([0, 1])
]

rates = known.groupby("task_done")["exists_at_anchor"].agg(
    ["count", "mean"]
)

rates["existence_rate_pct"] = rates["mean"] * 100

print(rates.to_string())

rates.to_csv("results/rq2_excluding_truncated.csv")