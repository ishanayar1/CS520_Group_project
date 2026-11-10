
import pandas as pd
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "specmine-official/data/openspec_code_refs.parquet"
RESULTS_DIR = BASE_DIR / "results"

RESULTS_DIR.mkdir(exist_ok=True)

# Load dataset
df = pd.read_parquet(DATA_PATH)

# Classify each reference based on its existence result
df["path_status"] = df["exists_at_anchor"].map({
    1.0: "exists",
    0.0: "missing"
}).fillna("unknown")

# Save reference-level results
classified = df[
    [
        "id",
        "repo_name",
        "artifact_path",
        "code_path",
        "task_done",
        "anchor_sha",
        "exists_at_anchor",
        "path_status",
        "resolved_path"
    ]
]

classified.to_csv(
    RESULTS_DIR / "classified_refs.csv",
    index=False
)

# Calculate statistics by task completion status
summary = (
    df.groupby("task_done")
    .agg(
        total_references=("id", "size"),
        existing_paths=("path_status", lambda x: (x == "exists").sum()),
        missing_paths=("path_status", lambda x: (x == "missing").sum()),
        unknown_paths=("path_status", lambda x: (x == "unknown").sum())
    )
    .reset_index()
)

# Calculate existence rate using only known results
summary["known_references"] = (
    summary["existing_paths"] + summary["missing_paths"]
)

summary["existence_rate_pct"] = (
    summary["existing_paths"] /
    summary["known_references"] * 100
)

# Save summary statistics
summary.to_csv(
    RESULTS_DIR / "summary_statistics.csv",
    index=False
)

print("\nRQ2 Summary Statistics:")
print(summary.to_string(index=False))

print("\nResults saved to:", RESULTS_DIR)
