import pandas as pd

df = pd.read_parquet("../../specmine-official/data/openspec_code_refs.parquet")

unresolved = df[
    (df["exists_at_anchor"] == 1)
    & df["resolved_path"].isna()
].copy()

resolved = df[
    (df["exists_at_anchor"] == 1)
    & df["resolved_path"].notna()
].copy()

print("=== EXISTING REFERENCES ===")
print("With resolved_path:", len(resolved))
print("Without resolved_path:", len(unresolved))

print("\n=== SAMPLE UNRESOLVED PATHS ===")
print(
    unresolved[
        ["repo_name", "code_path", "anchor_sha"]
    ].sample(15, random_state=42).to_string(index=False)
)

print("\n=== PATH CHARACTERISTICS ===")

for name, subset in [
    ("Resolved", resolved),
    ("Unresolved", unresolved)
]:
    paths = subset["code_path"].fillna("").astype(str)

    print(f"\n{name}:")
    print("Absolute-style paths:", paths.str.startswith("/").sum())
    print("Paths containing ../:", paths.str.contains("../", regex=False).sum())
    print("Paths containing backslashes:", paths.str.contains("\\", regex=False).sum())
    print("Paths containing spaces:", paths.str.contains(" ", regex=False).sum())
    print("Paths ending in /:", paths.str.endswith("/").sum())