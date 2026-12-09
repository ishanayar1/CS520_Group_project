"""Repo-level (cluster-aware) analysis of RQ2.

Refs inside one repo are not independent, so besides the pooled rate we report
per-repo rates, a paired comparison across repos, and a repo-cluster bootstrap CI.

Run from rq2/data_quality_validation/:
    python repo_level_analysis.py
Outputs: results/repo_level_summary.csv, results/repo_level_per_repo.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

DEFAULT_DATA = "../../specmine-official/data/openspec_code_refs.parquet"
OUT = Path("results")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=DEFAULT_DATA)
    ap.add_argument("--boot", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=520)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)

    df = pd.read_parquet(a.data)
    known = df[df["exists_at_anchor"].isin([0, 1])].copy()
    known["task_done"] = known["task_done"].astype(int)
    known["ex"] = known["exists_at_anchor"].astype(int)

    # pooled
    pooled = known.groupby("task_done")["ex"].agg(["mean", "sum", "count"])
    r_c, r_i = pooled.loc[1, "mean"] * 100, pooled.loc[0, "mean"] * 100
    print(f"known refs {len(known)} | completed {r_c:.2f}% | incomplete {r_i:.2f}% | gap {r_c - r_i:.2f}pp")

    # per repo
    g = known.groupby(["repo_name", "task_done"])["ex"].agg(["mean", "count"]).unstack("task_done")
    g.columns = [f"{s}_{'completed' if t == 1 else 'incomplete'}" for s, t in g.columns]
    both = g.dropna(subset=["mean_completed", "mean_incomplete"]).copy()
    both["gap_pp"] = (both["mean_completed"] - both["mean_incomplete"]) * 100
    g.to_csv(OUT / "repo_level_per_repo.csv")

    n = len(both)
    higher = int((both.gap_pp > 0).sum())
    lower = int((both.gap_pp < 0).sum())
    equal = n - higher - lower
    try:
        p = wilcoxon(both.gap_pp[both.gap_pp != 0]).pvalue
    except ValueError:
        p = float("nan")
    print(f"repos with both groups {n} | completed higher {higher} / equal {equal} / incomplete higher {lower}")
    print(f"median per-repo gap {both.gap_pp.median():.2f}pp | Wilcoxon p={p:.4f}")

    # cluster bootstrap: resample repos with replacement
    rng = np.random.default_rng(a.seed)
    by_repo = {r: d[["task_done", "ex"]].to_numpy() for r, d in known.groupby("repo_name")}
    repos = list(by_repo)
    gaps = []
    for _ in range(a.boot):
        pick = rng.choice(len(repos), len(repos), replace=True)
        arr = np.vstack([by_repo[repos[i]] for i in pick])
        c, i_ = arr[arr[:, 0] == 1, 1], arr[arr[:, 0] == 0, 1]
        if len(c) and len(i_):
            gaps.append((c.mean() - i_.mean()) * 100)
    lo, hi = np.percentile(gaps, [2.5, 97.5])
    print(f"cluster-bootstrap 95% CI for gap: [{lo:.2f}, {hi:.2f}] pp ({len(gaps)} resamples)")

    # concentration
    share = known["repo_name"].value_counts(normalize=True)
    print(f"top repo {share.iloc[0]*100:.1f}% of known refs ({share.index[0]}); top-5 {share.iloc[:5].sum()*100:.1f}%")

    # leave-top-repo-out
    k2 = known[known["repo_name"] != share.index[0]]
    m = k2.groupby("task_done")["ex"].mean() * 100
    print(f"excluding top repo: completed {m[1]:.2f}% incomplete {m[0]:.2f}% gap {m[1]-m[0]:.2f}pp")

    pd.DataFrame([{
        "known_refs": len(known), "completed_rate": r_c, "incomplete_rate": r_i, "pooled_gap_pp": r_c - r_i,
        "repos_with_both": n, "completed_higher": higher, "equal": equal, "incomplete_higher": lower,
        "median_repo_gap_pp": both.gap_pp.median(), "wilcoxon_p": p,
        "boot_ci_lo": lo, "boot_ci_hi": hi,
        "top_repo_share": share.iloc[0], "top5_share": share.iloc[:5].sum(),
        "gap_excl_top_repo_pp": m[1] - m[0],
    }]).to_csv(OUT / "repo_level_summary.csv", index=False)


if __name__ == "__main__":
    main()
