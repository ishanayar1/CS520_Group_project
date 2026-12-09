"""
Pool all historical-validation CSVs (results/historical_validation*.csv) and report:
  1. Agreement with SpecMine labels (strict / lenient)
  2. For label=1 refs: share with an EXACT path match, by task status, path kind, resolved_path
Run from rq2/data_quality_validation:   python summarize_validation.py
Writes results/validation_pooled_summary.csv
"""
import math
from pathlib import Path
import pandas as pd
from scipy.stats import fisher_exact

R = Path("results")
files = [f for f in R.glob("historical_validation*.csv") if not f.name.endswith("_summary.csv")]
df = pd.concat([pd.read_csv(f).assign(source=f.stem) for f in files]).drop_duplicates("id")
chk = df[~df.result.isin(["fetch_failed", "non_literal"])].copy()
chk["strict"] = chk.result.isin(["exact", "exact_dir"]).astype(int)
chk["lenient"] = chk.result.isin(["exact", "exact_dir", "suffix", "filename_only"]).astype(int)
chk["bare_filename"] = ~chk.code_path.astype(str).str.contains("/")

def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d * 100, (c + h) / d * 100

print(f"Files pooled: {[f.name for f in files]}")
print(f"References: {len(df)} | fetch failed {(df.result=='fetch_failed').sum()} | "
      f"non-literal {(df.result=='non_literal').sum()} | checked {len(chk)}")

print("\n=== 1. SpecMine label 0 ('absent') ===")
z = chk[chk.specmine_label == 0]
print(f"n={len(z)}, actually found (lenient) = {z.lenient.sum()}")
lo, hi = wilson(int(z.lenient.sum()), len(z))
print(f"error rate 95% Wilson CI: {lo:.1f}% - {hi:.1f}%")

print("\n=== 2. SpecMine label 1 ('exists'): how often is it an EXACT path? ===")
one = chk[chk.specmine_label == 1]
rows = []
def report(name, g):
    k, n = int(g.strict.sum()), len(g)
    lo, hi = wilson(k, n)
    rows.append({"group": name, "n": n, "exact": k, "exact_pct": round(k / n * 100, 1) if n else None,
                 "ci_low": round(lo, 1), "ci_high": round(hi, 1)})
report("all label=1", one)
report("completed tasks", one[one.task_done == 1])
report("incomplete tasks", one[one.task_done == 0])
report("bare filename", one[one.bare_filename])
report("path with directories", one[~one.bare_filename])
report("has resolved_path", one[one.has_resolved_path])
report("no resolved_path", one[~one.has_resolved_path])
out = pd.DataFrame(rows)
print(out.to_string(index=False))

def fisher(a, b, label):
    t = [[int(a.strict.sum()), len(a) - int(a.strict.sum())],
         [int(b.strict.sum()), len(b) - int(b.strict.sum())]]
    _, p = fisher_exact(t)
    print(f"Fisher exact, {label}: p = {p:.3f}   (exploratory; refs in one repo are not independent)")

fisher(one[one.task_done == 1], one[one.task_done == 0], "completed vs incomplete")
fisher(one[one.bare_filename], one[~one.bare_filename], "bare filename vs with directories")
fisher(one[one.has_resolved_path], one[~one.has_resolved_path], "has vs no resolved_path")

print("\n=== 3. Result breakdown for label=1 ===")
print(one.result.value_counts().to_string())
print(f"\nRepositories in checked sample: {chk.repo_name.nunique()}; "
      f"max refs from one repo: {chk.repo_name.value_counts().iloc[0]}")
print("NOTE: the sample is stratified, not random. Report these as sample percentages,")
print("      NOT as SpecMine's overall accuracy.")
out.to_csv(R / "validation_pooled_summary.csv", index=False)
