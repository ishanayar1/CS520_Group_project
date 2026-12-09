"""
Why do some references have NO exists_at_anchor label (NaN)?
Checks: (a) is it all-or-nothing per artifact file, (b) which repos, (c) archived vs active changes,
(d) does the unknown rate differ by task status, and is that explained by archived status.
Run from rq2/data_quality_validation:   python investigate_unknown_labels.py [--data PATH]
Writes results/unknown_label_by_repo.csv
"""
import argparse
from pathlib import Path
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="../../specmine-official/data/openspec_code_refs.parquet")
a = ap.parse_args()
Path("results").mkdir(exist_ok=True)

df = pd.read_parquet(a.data)
df["unknown"] = df.exists_at_anchor.isna()
df["archived"] = df.artifact_path.astype(str).str.contains("/archive/", case=False)
print(f"Rows {len(df):,} | unknown {df.unknown.sum():,} ({df.unknown.mean()*100:.2f}%)")
print("exists_at_anchor value counts:\n", df.exists_at_anchor.value_counts(dropna=False).to_string())

print("\n=== (a) all-or-nothing per artifact file? ===")
g = df.groupby(["repo_name", "artifact_path"]).unknown.agg(["sum", "count"])
mixed = g[(g["sum"] > 0) & (g["sum"] < g["count"])]
print(f"artifact files with unknowns: {(g['sum'] > 0).sum():,}; partly unknown (mixed): {len(mixed):,}")

print("\n=== (b) repository concentration ===")
r = df.groupby("repo_name").unknown.agg(unknown="sum", total="count")
r["unknown_pct"] = (r.unknown / r.total * 100).round(1)
r = r.sort_values("unknown", ascending=False)
r.to_csv("results/unknown_label_by_repo.csv")
print(r.head(8).to_string())
tot = r.unknown.sum()
print(f"top 1 repo = {r.unknown.iloc[0]/tot*100:.1f}% of unknowns; top 5 = {r.unknown.iloc[:5].sum()/tot*100:.1f}%")

print("\n=== (c) archived vs active changes ===")
print(df.groupby("archived").unknown.agg(unknown_pct=lambda s: round(s.mean()*100, 2), n="count").to_string())

print("\n=== (d) unknown rate by task status, split by archived ===")
t = df[df.task_done.isin([0, 1])]
print(t.groupby(["archived", "task_done"]).unknown.agg(unknown_pct=lambda s: round(s.mean()*100, 2), n="count").to_string())
print("\nUnknown rate by task status, EXCLUDING the top repo:")
t2 = t[t.repo_name != r.index[0]]
print(t2.groupby("task_done").unknown.agg(unknown_pct=lambda s: round(s.mean()*100, 2), n="count").to_string())
print("\nIf the task_done difference shrinks inside each archived group or without the top repo,")
print("it is explained by archived status / one repository, not by task status itself.")
