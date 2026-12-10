"""
Add GitHub links to the manual-review sheet so each case can be checked in a minute.
Adds: artifact_path (the OpenSpec file that mentions the path), artifact_url (that file at the
anchor commit - read the sentence that mentions the path), tree_url (the repo at that commit).
Run from rq2/data_quality_validation:   python make_review_sheet.py [--data PATH]
Output: results/nonexact_cases_for_review_links.csv   (open in Excel / VS Code)
"""
import argparse
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="../../specmine-official/data/openspec_code_refs.parquet")
a = ap.parse_args()

rev = pd.read_csv("results/nonexact_cases_for_review.csv")
src = pd.read_parquet(a.data, columns=["id", "artifact_path"]).drop_duplicates("id")
rev = rev.merge(src, on="id", how="left")
rev["artifact_url"] = ("https://github.com/" + rev.repo_name + "/blob/" + rev.anchor_sha + "/"
                       + rev.artifact_path.fillna(""))
rev["tree_url"] = "https://github.com/" + rev.repo_name + "/tree/" + rev.anchor_sha
cols = ["id", "repo_name", "code_path", "task_done", "n_matches", "artifact_url", "tree_url",
        "your_category", "notes"]
rev[cols].to_csv("results/nonexact_cases_for_review_links.csv", index=False)
print(f"Wrote {len(rev)} rows to results/nonexact_cases_for_review_links.csv")
print(rev[["repo_name", "code_path", "artifact_url"]].head(3).to_string(index=False))
