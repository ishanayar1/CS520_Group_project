import pandas as pd
from pathlib import Path

df = pd.read_parquet("../../specmine-official/data/openspec_code_refs.parquet")

Path("results").mkdir(exist_ok=True)

# A reference is identified by repository, commit, and code path.
keys = ["repo_name", "anchor_sha", "code_path"]

# Only use records with known labels and anchor commits.
known = df[
    df["exists_at_anchor"].isin([0, 1])
    & df["anchor_sha"].notna()
    & df["code_path"].notna()
].copy()

print("=== LABEL CONSISTENCY ===")

print("Known references:", len(known))

# Count repeated references.
groups = known.groupby(keys, dropna=False)

repeated = groups.size().reset_index(name="reference_count")
repeated = repeated[repeated["reference_count"] > 1]

print("Repeated repository/commit/path combinations:", len(repeated))

# Find combinations with contradictory labels.
conflicts = groups["exists_at_anchor"].nunique().reset_index(
    name="distinct_labels"
)

conflicts = conflicts[conflicts["distinct_labels"] > 1]

print("Combinations with conflicting existence labels:", len(conflicts))

# Save any conflicting records for inspection.
if len(conflicts) > 0:
    conflict_records = known.merge(
        conflicts[keys],
        on=keys,
        how="inner"
    )

    conflict_records.to_csv(
        "results/conflicting_labels.csv",
        index=False
    )

    print("\nExample conflicts:")
    print(conflict_records.head(10).to_string(index=False))

else:
    print("No conflicting labels found.")

# Check whether resolved_path is present for absent references.
absent_with_resolved = known[
    (known["exists_at_anchor"] == 0)
    & known["resolved_path"].notna()
]

print("\n=== RESOLUTION CONSISTENCY ===")
print(
    "Absent references with non-missing resolved_path:",
    len(absent_with_resolved)
)

absent_with_resolved.to_csv(
    "results/absent_with_resolved_path.csv",
    index=False
)