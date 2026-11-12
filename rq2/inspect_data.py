
import pandas as pd

# Load the OpenSpec code references dataset
df = pd.read_parquet(
    "specmine-official/data/openspec_code_refs.parquet"
)

# Number of rows and columns
print("Dataset shape:", df.shape)

# Column names and data types
print("\nColumn information:")
print(df.info())

# First five records
print("\nFirst five rows:")
print(df.head().to_string())

# Count completed and incomplete task references
print("\nTask completion distribution:")
print(df["task_done"].value_counts(dropna=False))

# Count existing, missing, and unknown code paths
print("\nPath existence distribution:")
print(df["exists_at_anchor"].value_counts(dropna=False))

# Compare path existence with resolved_path
print("\nPath existence vs resolved path availability:")
print(
    pd.crosstab(
        df["exists_at_anchor"].fillna(-1),
        df["resolved_path"].notna()
    )
)

# Count unique repositories and commits
print("\nUnique repositories:", df["repo_name"].nunique())
print("Unique anchor commits:", df["anchor_sha"].nunique())


# Keep only references with known path-existence results
valid_refs = df.dropna(subset=["exists_at_anchor"])

# Compare completed and incomplete task references
comparison = (
    valid_refs.groupby("task_done")["exists_at_anchor"]
    .agg(["count", "sum", "mean"])
)

# Convert the mean to a percentage
comparison["resolution_rate (%)"] = comparison["mean"] * 100

# Rename columns for readability
comparison = comparison.rename(columns={
    "count": "total_references",
    "sum": "existing_paths"
})

print("\nCompleted vs incomplete task references:")
print(comparison.to_string())



# References marked as existing but without a resolved path
missing_resolved = df[
    (df["exists_at_anchor"] == 1) &
    (df["resolved_path"].isna())
]

print("\nExisting references without resolved paths:")
print("Count:", len(missing_resolved))

# Display example records
print("\nFirst 10 examples:")
print(
    missing_resolved[
        ["repo_name", "artifact_path", "code_path",
         "anchor_sha", "task_done"]
    ].head(10).to_string(index=False)
)

# Count how many repositories are affected
print(
    "\nAffected repositories:",
    missing_resolved["repo_name"].nunique()
)




# Compare missing resolved paths by task completion status
print("\nMissing resolved paths by task status:")

print(
    pd.crosstab(
        df["task_done"],
        (df["exists_at_anchor"] == 1) &
        (df["resolved_path"].isna())
    )
)

# Check unknown existence results by task status
print("\nUnknown existence results by task status:")

print(
    pd.crosstab(
        df["task_done"],
        df["exists_at_anchor"].isna()
    )
)



print(df["exists_at_anchor"].value_counts(dropna=False))
print(df["exists_at_anchor"].unique())



# Load repository tree metadata
trees = pd.read_parquet(
    "specmine-official/data/repo_trees.parquet"
)

print("\nRepository tree dataset shape:")
print(trees.shape)

print("\nRepository tree information:")
trees.info()

print("\nTree fetch status:")
print(trees["status"].value_counts(dropna=False))

print("\nTruncated tree counts:")
print(trees["truncated"].value_counts(dropna=False))

print("\nFirst five repository tree records:")
print(trees.head().to_string(index=False))




# Load repository tree metadata
trees = pd.read_parquet(
    "specmine-official/data/repo_trees.parquet"
)

print("\nRepository tree dataset shape:")
print(trees.shape)

print("\nRepository tree information:")
trees.info()

print("\nTree fetch status:")
print(trees["status"].value_counts(dropna=False))

print("\nTruncated tree counts:")
print(trees["truncated"].value_counts(dropna=False))

print("\nFirst five repository tree records:")
print(trees.head().to_string(index=False))




# Get repositories with truncated tree listings
truncated_repos = trees.loc[
    trees["truncated"] == 1, "repo_name"
]

print("\nRepositories with truncated trees:")
print(truncated_repos.to_string(index=False))

# Find code references belonging to truncated repositories
affected_refs = df[
    df["repo_name"].isin(truncated_repos)
]

print("\nRQ2 references from truncated repositories:")
print(len(affected_refs))

print("\nAffected repositories represented in RQ2:")
print(affected_refs["repo_name"].nunique())

# Check path existence for affected references
print("\nPath existence in affected references:")
print(
    affected_refs["exists_at_anchor"]
    .value_counts(dropna=False)
)

# Check whether every RQ2 repository has tree metadata
missing_tree_metadata = (
    set(df["repo_name"]) - set(trees["repo_name"])
)

print("\nRQ2 repositories without tree metadata:")
print(len(missing_tree_metadata))
print(sorted(missing_tree_metadata))

print("\nTruncated repositories affecting RQ2:")
print(affected_refs["repo_name"].value_counts())