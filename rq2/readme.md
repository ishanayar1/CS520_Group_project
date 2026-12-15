# RQ2: Code Reference Validity in OpenSpec Tasks

**Research question.** For OpenSpec specifications that explicitly reference code paths, how often does the referenced code exist in the repository?

This folder contains everything needed to reproduce the RQ2 results in the report (Sections 3.3, 4.2 and 5.2). The work has three parts:

| Part | What it does | Where |
| --- | --- | --- |
| A. Descriptive analysis | Existence rate of referenced paths for completed vs. incomplete tasks | `rq2/` |
| B. Git validation and data quality | Checks SpecMine's `exists_at_anchor` labels against Git history; repository-level gap; unknown labels | `rq2/data_quality_validation/` |
| C. Missing-reference model | Logistic regression and random forest that flag references whose path does not exist | `rq2/ML model/` |

## Requirements

- Python 3.10+ (the ML run used Python 3.12.0)
- `git` on the PATH (Part B fetches file trees from GitHub and needs internet)

```bash
pip install pandas numpy scipy pyarrow matplotlib scikit-learn
```

The ML results were produced with pandas 3.0.6, pyarrow 26.0.0, matplotlib 3.11.2 and scikit-learn 1.9.1.

## Data

We use the SpecMine July 2026 release (curated GitHub-mirror sample). From the **project root**:

```bash
git clone https://github.com/shyamagarwal13/specmine-official.git
```

RQ2 uses `specmine-official/data/openspec_code_refs.parquet`: 30,435 references from 135 repositories, of which 26,513 are labeled present, 2,779 absent and 1,143 unknown (`exists_at_anchor` = 1 / 0 / missing). Other tables used:

- `openspec_artifact_files.parquet`: task text, needed by the task-status checks in Part B (step 6). If it is missing after cloning:

  ```bash
  curl -L -o specmine-official/data/openspec_artifact_files.parquet https://github.com/shyamagarwal13/specmine-official/raw/main/data/openspec_artifact_files.parquet
  ```

- `repo_trees.parquet`: repository tree metadata, needed only by two optional checks in Part B.

The full release is on Zenodo (DOI 10.5281/zenodo.22102779). Do not commit `specmine-official/` or any `.parquet` file.

## Part A: Descriptive analysis

Existence rate by task status (`task_done`), excluding unknown labels from the denominator:

| Task status | References | Present | Absent | Unknown | Existence rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Incomplete | 5,125 | 3,716 | 828 | 581 | 81.78% |
| Completed | 25,310 | 22,797 | 1,951 | 562 | 92.12% |

The 10.34 percentage-point gap is the headline number in Section 4.2.

Scripts: `analyze_refs.py` (classifies references and writes summary statistics), `existence_plot.py` (figure), `test_analysis.py` (unit tests), `inspect_data.py` (data exploration).

```bash
cd rq2
python analyze_refs.py
python existence_plot.py
python -m unittest test_analysis.py -v
```

Outputs are saved under `results/`: `classified_refs.csv`, `summary_statistics.csv`, `figures/existence_rates.png`.

## Part B: Git validation and data quality

**Run all commands in this part from `rq2/data_quality_validation/`.** The scripts read data from `../../specmine-official/` and write to `results/`.

```bash
cd rq2/data_quality_validation
```

| Step | Command | Output | Used in report |
| --- | --- | --- | --- |
| 1 | `python historical_validation.py --plan main`<br>`python historical_validation.py --plan missing_resolved`<br>`python historical_validation.py --plan label1_extra` | `historical_validation*.csv` | Sec. 4.2 Git validation |
| 2 | `python summarize_validation.py` | `validation_pooled_summary.csv` | exact vs. loose matches; 44 of 44 absent labels truly absent |
| 3 | `python repo_level_analysis.py` | `repo_level_summary.csv`, `repo_level_per_repo.csv` | 49 / 10 / 40 repositories, Wilcoxon test, bootstrap interval |
| 4 | `python investigate_unknown_labels.py` | `unknown_label_by_repo.csv` | concentration of unknown labels |
| 5 | `python analyze_nonexact_matches.py` | `nonexact_ambiguity_summary.csv`, `nonexact_cases_for_review.csv` | ambiguous matches (62.5% / 37.5%) |
| 6 | `python check_task_done_continuation.py`<br>`python check_task_done_location.py` | `task_done_continuation_summary.csv`, `task_done_location_summary.csv` | task-status definitions (10.34 / 11.76 / 19.71 pp) |

After step 5, `make_review_sheet.py` adds GitHub links to the review cases (`nonexact_cases_for_review_links.csv`). The 13 manually reviewed ambiguous matches are in `results/manual_review_13.csv`.

How the Git validation works: from a stratified sample of 300 references (seed 520, at most 5 per repository), the script does a shallow, blobless fetch of each repository at its recorded commit and lists the file tree with `git ls-tree` (no file contents are downloaded). A path matches *exactly* if it is a file in the tree, and *loosely* if the file name matches or the path is a suffix of a longer path.

Optional data-quality checks (summarized in `rq2_validation_summary.md`; run each with `python <script>` from the same folder):

| Script | Output |
| --- | --- |
| `data_quality.py` | `unknown_by_repo.csv`, `missing_resolved_by_repo.csv`, `data_quality_by_task.csv`, `resolved_path_by_task.csv` |
| `check_label_consistency.py` | `conflicting_labels.csv`, `absent_with_resolved_path.csv` |
| `analyze_tree_completeness.py` | `rq2_excluding_truncated.csv` (needs `repo_trees.parquet`) |
| `sensitivity_analysis.py` | `rq2_sensitivity.csv`, `rq2_sensitivity.png` |
| `visualize_missing.py` | `rq2_missing_values.png` |
| `visualize_robustness.py` | `rq2_robustness.png` (needs `repo_trees.parquet`) |

Notes:

- The defaults of `historical_validation.py` reproduce the report: `--seed 520`, `--per-repo-cap 5`, `--workers 4`, `--scale 1.0`. Use `--scale 0.1` for a quick test run.
- Step 1 fetches live GitHub data and takes a while. The sample is deterministic, but if a repository was deleted or changed after our run, or a fetch fails (about 6% failed for us), the counts can differ slightly from the report.
- The Git validation uses stratified samples, so its shares are not overall accuracy.
- Running a script overwrites its output files in `results/`.

## Part C: Missing-reference model

**Task.** Flag references whose path does not exist (positive class: `exists_at_anchor == 0`). References with unknown labels are removed, leaving 29,292 references from 133 repositories (26,513 present, 2,779 missing; missing prevalence 9.49%).

**Features.**

- `task_done`: 1 for a checked-off task, 0 otherwise
- `path_length`: number of characters in `code_path`
- `folder_depth`: number of directory components before the file name
- `extension`: last file suffix in lowercase (`[none]` if there is none), one-hot encoded

**Models** (four configurations):

- Always present: constant baseline that never flags a reference
- Logistic regression using `task_done` only
- Logistic regression using all four features
- Random forest using all four features (200 trees, `min_samples_leaf=10`, `random_state=42`)

Both logistic regressions and the random forest use balanced class weights. The logistic regressions use `solver="lbfgs"` and `max_iter=1000`.

**Evaluation.** Five-fold `StratifiedGroupKFold` (shuffled, seed 42), grouped by repository, so no repository appears in both training and test data. Scaling and encoding are fitted inside each training fold. A reference is flagged when its missing-class score is at least 0.50. Precision, recall, F1 and balanced accuracy use these flags; average precision and the precision-recall curves use the scores. The script checks that no repository appears in both train and test in any fold.

**Run** (from the project root):

```bash
python "rq2/ML model/logistic_regression.py"
```

**Outputs** (in the `results/` folder of `rq2/ML model/`):

| File | Content | Used in report |
| --- | --- | --- |
| `model_comparison.csv` | Pooled out-of-fold metrics for the four models | Table 3 |
| `fold_metrics.csv` | The same metrics for each fold (blank precision = zero flags) | |
| `precision_recall_comparison.png` | Precision-recall curves, average precision and the 0.50 operating points | Figure 2 (left) |
| `confusion_matrices.png` | Full-model confusion matrices at 0.50 | Figure 2 (right) |
| `metrics.csv`, `precision_recall.png` | Archived output of the original logistic regression run | |

## Report mapping

| Report | Source |
| --- | --- |
| Sec. 4.2, completion gap (92.1% vs. 81.8%) | Part A; Part B steps 3 and 6 |
| Sec. 4.2, Git validation | Part B steps 1, 2 and 5 |
| Sec. 4.2, unknown labels | Part B step 4 |
| Sec. 4.2, Table 3 and Figure 2 | Part C |

## Limitations

- Existence labels come from SpecMine and are checked independently only on a sample (Part B). "Present" is a looser match than the written path: only about 52% of sampled present references match exactly.
- 1,143 references have unknown labels, concentrated in a few repositories.
- 3,024 references labeled present have no populated `resolved_path`.
- One repository with truncated tree metadata, `carverauto/serviceradar`, contributes 970 references.
- Path existence does not show that a task was implemented correctly.
