from pathlib import Path
import pandas as pd

R = Path("results")
files = [f for f in R.glob("historical_validation*.csv") if not f.name.endswith("_summary.csv")]
df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True).drop_duplicates("id")
ne = df[(df.specmine_label == 1) & df.result.isin(["suffix", "filename_only", "basename_only"])].copy()
ne["candidates"] = pd.cut(ne.n_matches, [0, 1, 3, 10, 10**9], labels=["1", "2-3", "4-10", ">10"])
print(f"Non-exact 'exists' references: {len(ne)} (from {ne.repo_name.nunique()} repositories)")

print("\nNumber of candidate files, by result type:")
t = pd.crosstab(ne.result, ne.candidates)
print(t.to_string())

uniq = (ne.n_matches == 1).mean() * 100
amb = (ne.n_matches > 1).mean() * 100
print(f"\nExactly one candidate: {uniq:.1f}% | several candidates: {amb:.1f}%")
print(f"Median candidates: {ne.n_matches.median():.0f} | max: {ne.n_matches.max()}")

print("\nBy task status (share with several candidates):")
print(ne.groupby("task_done").n_matches.agg(n="count", pct_ambiguous=lambda s: round((s > 1).mean() * 100, 1)).to_string())

out = ne.groupby("result").n_matches.agg(n="count", one_candidate=lambda s: (s == 1).sum(),
                                          several=lambda s: (s > 1).sum(), median="median").reset_index()
out.to_csv(R / "nonexact_ambiguity_summary.csv", index=False)

# review sheet: ambiguous cases, completed tasks first, one per repo-path
rev = (ne[ne.n_matches > 1].sort_values(["task_done", "n_matches"], ascending=[False, False])
       .drop_duplicates(["repo_name", "code_path"]).head(40)
       [["id", "repo_name", "anchor_sha", "code_path", "task_done", "result", "n_matches"]].copy())
rev["your_category"] = ""
rev["notes"] = ""
rev.to_csv(R / "nonexact_cases_for_review.csv", index=False)
print(f"\nWrote {len(rev)} ambiguous cases to results/nonexact_cases_for_review.csv for manual review.")
print("Suggested categories: same_name_different_file | monorepo_prefix | renamed_or_moved | "
      "parser_artifact | cannot_determine")
