import argparse
import os
import shutil
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

DEFAULT_DATA = "../../specmine-official/data/openspec_code_refs.parquet"
OUT_DIR = Path("results")

# plan -> (quotas {(task_done, label): n}, frame filter, output name)
# Label 0 is over-sampled in "main": there are far fewer of them and they show whether
# SpecMine misses files that actually exist.
PLANS = {
    "main": ({(1, 1): 30, (0, 1): 20, (1, 0): 25, (0, 0): 25}, None, "historical_validation"),
    "missing_resolved": ({(1, 1): 50, (0, 1): 50}, "missing_resolved",
                         "historical_validation_missing_resolved"),
    "label1_extra": ({(1, 1): 60, (0, 1): 40}, None, "historical_validation_label1_extra"),
}

ENV = dict(
    os.environ,
    GIT_TERMINAL_PROMPT="0",   # never ask for a password (deleted/private repos)
    GCM_INTERACTIVE="never",   # never open a Windows credential pop-up
)


def git(args, cwd, timeout):
    return subprocess.run(
        ["git", "-c", "credential.helper="] + args,
        cwd=cwd, env=ENV, capture_output=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )


def fetch_tree(repo, sha, timeout=180):
    """Return (list_of_file_paths, error_message) for the repo at the given commit."""
    tmp = tempfile.mkdtemp(prefix="hv_")
    try:
        git(["init", "-q", "--bare"], tmp, 30)
        git(["remote", "add", "origin", f"https://github.com/{repo}.git"], tmp, 30)
        r = git(["fetch", "-q", "--depth=1", "--filter=blob:none", "origin", sha], tmp, timeout)
        if r.returncode != 0:
            lines = r.stderr.strip().splitlines()
            return None, (lines[-1] if lines else "fetch failed")[:200]
        r = git(["ls-tree", "-r", "-z", "--name-only", "FETCH_HEAD"], tmp, 120)
        if r.returncode != 0:
            return None, "ls-tree failed"
        return [p for p in r.stdout.split("\0") if p], ""
    except subprocess.TimeoutExpired:
        return None, "timeout"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build_index(files):
    fileset = set(files)
    dirset = set()
    for f in files:
        parts = f.split("/")
        for i in range(1, len(parts)):
            dirset.add("/".join(parts[:i]))
    names = Counter(f.rsplit("/", 1)[-1] for f in files)
    return fileset, dirset, names


def classify(code_path, files, index):
    fileset, dirset, names = index
    p = str(code_path).strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    p = p.lstrip("/").rstrip("/") if p.endswith("/") else p.lstrip("/")
    if not p or any(c in p for c in "<>*{}$"):
        return "non_literal", 0
    if p in fileset:
        return "exact", 1
    if p in dirset:
        return "exact_dir", 1
    base = p.rsplit("/", 1)[-1]
    if "/" in p:
        n = sum(1 for f in files if f.endswith("/" + p))
        if n:
            return "suffix", n
        if names.get(base):
            return "basename_only", names[base]
    elif names.get(base):
        return "filename_only", names[base]
    return "not_found", 0


def already_sampled_ids():
    ids = set()
    for f in OUT_DIR.glob("historical_validation*.csv"):
        if f.name.endswith("_summary.csv"):
            continue
        try:
            ids |= set(pd.read_csv(f, usecols=["id"]).id)
        except Exception:
            pass
    return ids


def draw_sample(df, quotas, frame_filter, seed, scale, per_repo_cap, exclude_ids):
    if frame_filter == "missing_resolved":
        df = df[(df.exists_at_anchor == 1) & df.resolved_path.isna()]
    df = df[~df.id.isin(exclude_ids)]
    chosen, repo_count = [], {}
    for (td, lab), quota in quotas.items():
        quota = max(1, round(quota * scale))
        pool = df[(df.task_done == td) & (df.exists_at_anchor == lab)]
        pool = pool.drop_duplicates(["repo_name", "anchor_sha", "code_path"])
        pool = pool.sample(frac=1, random_state=seed)
        taken = 0
        for row in pool.itertuples():
            if repo_count.get(row.repo_name, 0) >= per_repo_cap:
                continue
            chosen.append(row.id)
            repo_count[row.repo_name] = repo_count.get(row.repo_name, 0) + 1
            taken += 1
            if taken >= quota:
                break
    return df[df.id.isin(chosen)].copy()


def validate_group(key, rows):
    repo, sha = key
    files, err = fetch_tree(repo, sha)
    out = []
    index = build_index(files) if files is not None else None
    for r in rows.itertuples():
        if files is None:
            result, n = "fetch_failed", 0
        else:
            result, n = classify(r.code_path, files, index)
        out.append({
            "id": r.id, "repo_name": repo, "anchor_sha": sha,
            "code_path": r.code_path, "task_done": int(r.task_done),
            "specmine_label": int(r.exists_at_anchor),
            "has_resolved_path": bool(pd.notna(r.resolved_path)),
            "result": result, "n_matches": n, "error": err,
        })
    return out


def summarize(out_path, plan, summary_path):
    res = pd.read_csv(out_path)
    checked = res[~res.result.isin(["fetch_failed", "non_literal"])].copy()
    print(f"\n=== VALIDATION SUMMARY (plan: {plan}) ===")
    print(f"References in sample:        {len(res)}")
    print(f"Fetch failed:                {(res.result == 'fetch_failed').sum()}")
    print(f"Non-literal paths (skipped): {(res.result == 'non_literal').sum()}")
    print(f"Checked:                     {len(checked)}")
    if checked.empty:
        return
    print("\nResult by task status and SpecMine label:")
    print(pd.crosstab([checked.task_done, checked.specmine_label], checked.result))

    checked["strict"] = checked.result.isin(["exact", "exact_dir"]).astype(int)
    checked["lenient"] = checked.result.isin(
        ["exact", "exact_dir", "suffix", "filename_only"]).astype(int)
    rows = []
    for name in ("strict", "lenient"):
        for lab, g in checked.groupby("specmine_label"):
            rows.append({"definition": name, "specmine_label": lab, "n": len(g),
                         "agreement_pct": round((g[name] == lab).mean() * 100, 1)})
        rows.append({"definition": name, "specmine_label": "all", "n": len(checked),
                     "agreement_pct": round((checked[name] == checked.specmine_label).mean() * 100, 1)})
    summary = pd.DataFrame(rows)
    print("\nAgreement with SpecMine labels:")
    print(summary.to_string(index=False))
    summary.to_csv(summary_path, index=False)
    print("\nstrict  = exact path or directory exists at the anchor commit")
    print("lenient = strict, or the path/file name exists somewhere deeper in the tree")
    if plan != "main":
        print("\nShare of each result among checked refs:")
        print((checked.result.value_counts(normalize=True) * 100).round(1).to_string())
    print("\nNext: run  python summarize_validation.py  to pool all plans.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", choices=list(PLANS), default="main")
    ap.add_argument("--data", default=DEFAULT_DATA)
    ap.add_argument("--seed", type=int, default=520)
    ap.add_argument("--scale", type=float, default=1.0, help="multiply sample quotas (0.1 = quick test)")
    ap.add_argument("--per-repo-cap", type=int, default=5)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    quotas, frame_filter, out_name = PLANS[args.plan]
    OUT_DIR.mkdir(exist_ok=True)
    out_path = OUT_DIR / f"{out_name}.csv"
    summary_path = OUT_DIR / f"{out_name}_summary.csv"

    df = pd.read_parquet(args.data)
    known = df[df.exists_at_anchor.isin([0, 1]) & df.task_done.isin([0, 1]) & df.anchor_sha.notna()]
    done = set(pd.read_csv(out_path).id) if out_path.exists() else set()
    exclude = already_sampled_ids() - done       # never re-sample refs used by another plan
    sample = draw_sample(known, quotas, frame_filter, args.seed, args.scale,
                         args.per_repo_cap, exclude)
    print(f"Plan '{args.plan}': {len(sample)} references from {sample.repo_name.nunique()} repositories")

    todo = sample[~sample.id.isin(done)]
    groups = list(todo.groupby(["repo_name", "anchor_sha"]))
    print(f"To fetch: {len(groups)} (repo, commit) pairs ({len(done)} references already done)")

    finished = 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = {ex.submit(validate_group, k, g): k for k, g in groups}
        for fut in as_completed(futures):
            rows = pd.DataFrame(fut.result())
            rows.to_csv(out_path, mode="a", header=not out_path.exists(), index=False)
            finished += 1
            print(f"  [{finished}/{len(groups)}] {futures[fut][0]} -> {rows.result.iloc[0]}")

    if out_path.exists():
        summarize(out_path, args.plan, summary_path)


if __name__ == "__main__":
    main()