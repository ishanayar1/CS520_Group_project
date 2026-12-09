import pandas as pd

df = pd.read_parquet("../../specmine-official/data/openspec_code_refs.parquet")

# 1. References with missing existence labels
unknown = df[df["exists_at_anchor"].isna()]

print("=== UNKNOWN EXISTENCE LABELS ===")
print("Total:", len(unknown))
print("Repositories affected:", unknown["repo_name"].nunique())

print("\nTop 10 repositories with unknown labels:")
print(unknown["repo_name"].value_counts().head(10))

print("\nTask completion status:")
print(unknown["task_done"].value_counts(dropna=False))

# 2. Existing references without resolved paths
missing_resolved = df[
    (df["exists_at_anchor"] == 1)
    & (df["resolved_path"].isna())
]

print("\n=== EXISTING REFERENCES WITHOUT RESOLVED PATH ===")
print("Total:", len(missing_resolved))
print("Repositories affected:", missing_resolved["repo_name"].nunique())

print("\nTop 10 repositories:")
print(missing_resolved["repo_name"].value_counts().head(10))

print("\nExample records:")
print(
    missing_resolved[
        ["repo_name", "code_path", "anchor_sha", "resolved_path"]
    ].head(5).to_string(index=False)
)

# 3. Save summaries
unknown.groupby("repo_name").size().reset_index(
    name="unknown_count"
).to_csv("results/unknown_by_repo.csv", index=False)

missing_resolved.groupby("repo_name").size().reset_index(
    name="missing_resolved_count"
).to_csv("results/missing_resolved_by_repo.csv", index=False)

print("\nCSV files saved to results/")
print("\n=== DATA QUALITY BY TASK STATUS ===")

summary = df.groupby("task_done").agg(
    total_references=("id", "size"),
    missing_anchor=("anchor_sha", lambda x: x.isna().sum()),
    unknown_existence=("exists_at_anchor", lambda x: x.isna().sum()),
    missing_resolved=("resolved_path", lambda x: x.isna().sum())
)

summary["unknown_rate_pct"] = (
    summary["unknown_existence"]
    / summary["total_references"] * 100
)

print(summary.to_string())

print("\n=== EXISTING REFERENCES WITHOUT RESOLVED PATH BY TASK ===")

existing = df[df["exists_at_anchor"] == 1].copy()

resolved_summary = existing.groupby("task_done").agg(
    existing_references=("id", "size"),
    missing_resolved=("resolved_path", lambda x: x.isna().sum())
)

resolved_summary["missing_resolved_rate_pct"] = (
    resolved_summary["missing_resolved"]
    / resolved_summary["existing_references"] * 100
)

print(resolved_summary.to_string())

summary.to_csv("results/data_quality_by_task.csv")
resolved_summary.to_csv("results/resolved_path_by_task.csv")