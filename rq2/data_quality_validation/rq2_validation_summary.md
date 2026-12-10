# RQ2 — Data Quality and Validation Summary

## Dataset

We analyzed 30,435 code-path references from 135 repositories in the curated SpecMine sample.

## 1. Missing-Value Analysis

We identified 1,143 references (3.76%) with missing `exists_at_anchor` values. All 1,143 records also had missing `anchor_sha` values.

Missing existence labels were more common among incomplete-task references (11.34%) than completed-task references (2.22%).

The missing records were concentrated in 11 repositories.

## 2. Path-Resolution Analysis

Among 26,513 references labeled as existing, 3,024 (11.41%) had missing `resolved_path` values.

This occurred across 90 repositories. Preliminary path-format inspection did not identify a simple formatting explanation for these missing values.

The underlying cause remains unconfirmed. Section 7 shows that missing `resolved_path` is strongly associated with non-exact matches.

## 3. Internal Consistency Validation

We examined 29,292 references with known existence labels.

There were 1,089 repeated repository/commit/path combinations, but no combinations had conflicting existence labels.

Additionally, no references labeled as absent had a non-missing `resolved_path`.

These checks support internal consistency but do not independently establish historical correctness (see Section 7).

## 4. Repository-Tree Completeness

The repository-tree dataset contained 415 records, including 408 complete and seven truncated trees.

All 135 repositories represented in the RQ2 reference dataset had corresponding tree metadata.

Only one truncated repository, `carverauto/serviceradar`, contributed references to RQ2, accounting for 970 references.

## 5. Robustness Analysis

After excluding the truncated repository, the code-path existence rate increased from 81.78% to 82.48% for incomplete-task references and from 92.12% to 92.62% for completed-task references.

The difference remained approximately 10 percentage points, indicating that the main descriptive finding was not driven solely by the truncated repository.

Because references in the same repository are not independent, we also analyzed the gap at the repository level (`repo_level_analysis.py`). Among 99 repositories with both completed and incomplete references, completed tasks had a higher rate in 49, an equal rate in 10, and a lower rate in 40; the median per-repository gap was 0.00 pp. A repository-cluster bootstrap gave a 95% CI of 5.77 to 14.27 pp for the pooled gap (Wilcoxon signed-rank p = 0.018). The largest repository contributes 18.8% of the references, and excluding it reduces the gap to 8.60 pp. The gap is therefore not driven by one repository, but it is not uniform across repositories either.

## 6. Sensitivity to Missing Labels

We recomputed existence rates under three treatments of the 1,143 references with unknown labels: excluded (baseline), counted as absent, and counted as present. Completed tasks had higher rates in all three scenarios (baseline: 92.12% vs. 81.78%, a 10.34 pp gap; unknown as absent: 90.07% vs. 72.51%, 17.56 pp; unknown as present: 92.29% vs. 83.84%, 8.45 pp). The direction is stable, but the size of the gap depends on how missing labels are handled, because incomplete tasks have a higher unknown rate (11.34% vs. 2.22%).

We examined the unknown labels further (`investigate_unknown_labels.py`). Unknown labels are all-or-nothing per artifact file (126 files with unknowns, none partly unknown) and highly concentrated: one repository (`jeujai/Librarian`) accounts for 50.4% of them and five repositories for 90.0%. Unknown rates are higher for changes outside an `/archive/` path (16.19% vs. 1.63%; "archived" is inferred from the path, not an official field). The higher unknown rate for incomplete tasks persists within both groups (non-archived 21.40% vs. 12.12%; archived 5.16% vs. 1.14%) and after excluding the largest repository (4.78% vs. 1.35%), so it is not explained by archived status or one repository alone. The cause remains unknown.

## 7. Independent Historical Git Validation

The checks above rely on SpecMine's own labels. To test them independently, we checked a sample of references against the actual Git history.

### Method

- **Sample.** From references with a known label, a task status and an anchor commit, we drew a stratified random sample (seed 520, at most 5 references per repository per stratum) in three rounds, 300 references in total:
  1. *Main* (100): stratified by task status and SpecMine label; label 0 was over-sampled because those references are rarer.
  2. *Missing `resolved_path`* (100): references labeled "exists" whose `resolved_path` is empty.
  3. *Label 1 extra* (100): further references labeled "exists", 60 completed and 40 incomplete, excluding any already sampled.
- **Check.** For each unique (repository, anchor commit), we fetched only the commit and its file tree (`git fetch --depth=1 --filter=blob:none`, then `git ls-tree`), so no file contents were downloaded, and looked up the referenced path.
- **Categories.** `exact` (the path exists as written), `exact_dir` (the directory exists), `suffix` (the path exists under a deeper prefix), `filename_only` (a bare file name exists elsewhere), `basename_only` (only the last path component exists elsewhere), `not_found`, `non_literal` (placeholders such as `<name>` or `*`), `fetch_failed`.
- **Definitions.** *Strict* = `exact` or `exact_dir`. *Lenient* = strict plus `suffix` and `filename_only`.

Of the 300 references, 19 could not be fetched (about 6%, mainly deleted repositories or unreachable commits), 4 had non-literal paths, and 277 were checked.

### Results

- **Labeled "absent" (n = 44):** none of the 44 existed at the anchor commit, even under the lenient definition. This gives an observed error rate of 0 of 44 (95% Wilson CI 0.0% to 8.0%); we cannot rule out an error rate of up to about 8%.
- **Labeled "exists" (n = 141, excluding the targeted missing-`resolved_path` round):** 73 (51.8%, 95% CI 43.6% to 59.9%) were exact path matches. The rest were a same-named file elsewhere (85 across all rounds), a deeper matching path (`suffix`, 64) or only the last path component (`basename_only`, 11). Under the lenient definition about 97% matched.
- **By path form:** exact matches were 2 of 49 (4.1%) for bare file names versus 71 of 92 (77.2%) for paths with directories (Fisher exact p < 0.001).
- **By `resolved_path`:** references with a `resolved_path` were exact in 73 of 124 cases (58.9%); references without one were exact in 0 of 109 (0%, 95% CI 0.0% to 3.4%), including 17 from the non-targeted rounds.
- **By task status:** exact-match shares were 48.3% for completed tasks and 57.7% for incomplete tasks (Fisher p = 0.30, not significant). An early 100-reference sample had suggested a lower exact share for completed tasks (41% vs. 76%), but this did not hold in the larger sample and should not be reported as a finding.

### Interpretation

SpecMine's "absent" labels held up in our sample, but "exists" often means that a file with the same name, or the same path ending, exists somewhere in the repository, not that the referenced path exists as written. A missing `resolved_path` marks such non-exact matches. Because bare file names make up about 36.6% of references, the 10.34 pp difference between completed and incomplete tasks was measured under this looser definition. In our sample the exact-match share does not differ significantly by task status, so we cannot say whether the gap would shrink, persist or reverse under a strict definition.

### Manual review of ambiguous matches

Among the 160 non-exact "exists" references, 60 (37.5%) had several candidate files (up to 129), while 100 (62.5%) had a single candidate. Path-suffix matches were mostly unambiguous (56 of 64 had one candidate); bare file names much less so (41 of 85). To see what these ambiguous labels mean in practice, we reviewed 13 of the 40 most ambiguous cases (every third row, first reading the surrounding text of the OpenSpec `tasks.md`, then checking the repository tree at the anchor commit). The review is by one person and each case was judged from the document text, so it is a small illustration, not a measurement. The 40 candidate cases are listed in `results/nonexact_cases_for_review_links.csv` (the `your_category` column in that file is left blank); the 13 reviewed cases, with their categories, verification status and evidence, are in `results/manual_review_13.csv`.

| Category | Cases | Meaning |
|---|---|---|
| `missing_prefix` | 8 (7 verified in the tree, 1 inferred from a naming convention) | The document gives enough context (a heading naming a crate, a full path on another line) to tell which file is meant; only the directory is missing from the written path. |
| `cannot_determine` | 3 | Several candidate files remain plausible, even after reading the document. |
| `relative_path` | 1 | The path is relative to the file that contains it (`../../templates/...`), not to the repository root. |
| `parser_artifact` | 1 | Two file names joined by a slash (`swipe.go/facets.go`); the literal path does not exist, so the "exists" label is a false positive. |

In most reviewed cases, then, "exists" was a defensible label: a person can tell which file is meant. SpecMine's matching rule cannot, because it only sees the file name. The cases where even a person cannot decide (3 of 13) and the one false positive are the real reliability problem.

## 8. Where References Appear and What `task_done` Means

SpecMine's `task_done` appears to depend on the line a path is written on. We classified each reference by the first line of `tasks.md` that contains it in backticks (`check_task_done_continuation.py`, `check_task_done_location.py`; this uses the file content stored in the dataset, which is the latest version of each file and only approximates the anchor version).

- For references on the first line of a checked bullet (`- [x]`), `task_done = 1` in 100% of cases (23,615 of 23,615). For references on a wrapped continuation line of a checked bullet, it is 1 in only 6.4% (83 of 1,287), across 51 repositories.
- Of the 4,544 references with `task_done = 0` and a known label, only 1,534 (about one third) are written on a checkbox line. The rest are on continuation lines (684), plain list items (1,000), prose (485), section headings (181), or could not be located (660).

| Definition of task status | Completed | Incomplete | Gap |
|---|---|---|---|
| SpecMine `task_done` | 92.12% (n = 24,748) | 81.78% (n = 4,544) | 10.34 pp |
| Status of the whole bullet (continuation lines corrected) | 91.91% | 80.14% | 11.76 pp |
| Only references written on a checkbox line | 92.39% (n = 23,095) | 72.69% (n = 1,534) | 19.71 pp |

The direction is stable (completed higher) but the size of the gap depends on how task status is defined, because SpecMine's "incomplete" group contains many references that are not in an unchecked task. SpecMine may have chosen a line-based definition on purpose; we describe the pattern and do not call it an error. The results are exploratory, use simple line rules, and have not been validated by hand.

## 9. Limitations and Remaining Work

- The validation samples are stratified and not random, so the percentages describe the samples and must not be read as SpecMine's overall accuracy. Fully checking all 435,401 references in the full release was not done.
- References in the same repository are not independent (74 repositories in the checked sample, up to 15 references from one repository), so confidence intervals and p-values are approximate and exploratory.
- About 6% of sampled references could not be fetched (deleted repositories, unreachable commits); they are excluded.
- A "found" result means that a matching path exists at the anchor commit. It does not show that the code was changed to implement the task.
- The analysis uses the GitHub-mirror sample (30,435 references, 135 repositories), not the full 435,401 references.
- The reasons for missing anchor commits, missing `resolved_path` values and unknown labels remain unconfirmed.
- "Archived" status was inferred from the artifact path.
- The manual review covers 13 cases judged by one person; it illustrates the kinds of ambiguity and is not a measurement.
- The `task_done` analysis in Section 8 uses stored file content that may differ from the anchor version and simple line rules.
- Future work includes a larger manual review with a second reviewer, examining the dataset-generation methodology, re-running the validation on the full release, and coordinating missing-value handling with any predictive analysis.