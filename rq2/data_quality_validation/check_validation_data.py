import pandas as pd

# Load the dataset you already have
refs = pd.read_parquet("../../specmine-official/data/openspec_code_refs.parquet")

print("=== DATASET OVERVIEW ===")
print("Total references:", len(refs))
print("Unique repositories:", refs["repo_name"].nunique())
print("Columns:", refs.columns.tolist())

print("\n=== MISSING VALUES ===")
print("Missing anchor_sha:", refs["anchor_sha"].isna().sum())
print("Missing exists_at_anchor:", refs["exists_at_anchor"].isna().sum())
print("Missing resolved_path:", refs["resolved_path"].isna().sum())

# Check whether missing commits and missing labels overlap
both_missing = (
    refs["anchor_sha"].isna()
    & refs["exists_at_anchor"].isna()
).sum()

print("\nBoth anchor_sha and exists_at_anchor missing:", both_missing)

# Check existing paths with missing resolved_path
existing_without_resolved = (
    (refs["exists_at_anchor"] == 1)
    & refs["resolved_path"].isna()
).sum()

print("Existing paths without resolved_path:", existing_without_resolved)

# Display examples that can be checked using Git
print("\n=== EXAMPLE REFERENCES FOR GIT VALIDATION ===")

valid_refs = refs[
    refs["anchor_sha"].notna()
    & refs["exists_at_anchor"].isin([0, 1])
]

print(
    valid_refs[
        [
            "repo_name",
            "code_path",
            "anchor_sha",
            "exists_at_anchor",
            "resolved_path"
        ]
    ].head(5).to_string(index=False)
)