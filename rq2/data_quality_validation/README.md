# RQ2: Historical Git validation and data quality

Scripts and results for the RQ2 data-quality checks of the SpecMine `openspec_code_refs` labels
(Git validation, repository-level completion gap, unknown labels, task-status definitions).
The missing-reference models are in `../ML model/` (see its own README).
A written summary of all checks is in `rq2_validation_summary.md`.

**All scripts must be run from this folder** (`rq2/data_quality_validation/`): they read the data from
`../../specmine-official/` and write their outputs to `results/`.

## Requirements
- Python 3.10+ with `pandas`, `numpy`, `scipy`, `pyarrow`, `matplotlib`
- `git` on the PATH (the Git validation fetches file trees from GitHub and needs internet)

```
pip install pandas numpy scipy pyarrow matplotlib
```

## Data
We use the SpecMine July 2026 release, curated sample (GitHub mirror). From the **project root**:

```
git clone https://github.com/shyamagarwal13/specmine-official.git
```

The scripts read `specmine-official/data/openspec_code_refs.parquet` (override with `--data`, or `--data-dir` for the
task-status checks). The task-status checks (step 6) also need `specmine-official/data/openspec_artifact_files.parquet`.
If it is missing after cloning, download it (from the project root):

```
curl -L -o specmine-official/data/openspec_artifact_files.parquet https://github.com/shyamagarwal13/specmine-official/raw/main/data/openspec_artifact_files.parquet
```

The full release is on Zenodo (DOI 10.5281/zenodo.22102779).
Do not commit `specmine-official/` or any `.parquet` file.

## Reproducing the report numbers
First go to this folder (from the project root), then run the steps in order:

```
cd rq2/data_quality_validation
```

Outputs are written to `results/`.

| Step | Command | Output | Used in report |
|---|---|---|---|
| 1 | `python historical_validation.py --plan main`<br>`python historical_validation.py --plan missing_resolved`<br>`python historical_validation.py --plan label1_extra` | `historical_validation*.csv` | Sec. 4.2 Git validation |
| 2 | `python summarize_validation.py` | `validation_pooled_summary.csv` | exact vs. loose matches; 44 of 44 absent labels truly absent |
| 3 | `python repo_level_analysis.py` | `repo_level_summary.csv`, `repo_level_per_repo.csv` | 49 / 10 / 40 repositories, Wilcoxon test, bootstrap interval |
| 4 | `python investigate_unknown_labels.py` | `unknown_label_by_repo.csv` | concentration of unknown labels |
| 5 | `python analyze_nonexact_matches.py` | `nonexact_ambiguity_summary.csv`, `nonexact_cases_for_review.csv` | ambiguous matches (62.5% / 37.5%) |
| 6 | `python check_task_done_continuation.py`<br>`python check_task_done_location.py` | `task_done_continuation_summary.csv`, `task_done_location_summary.csv` | task-status definitions (10.34 / 11.76 / 19.71 pp) |

`make_review_sheet.py` (run after step 5) adds GitHub links to the review cases (`nonexact_cases_for_review_links.csv`).
The 13 manually reviewed ambiguous matches are in `results/manual_review_13.csv`.

### Other data-quality checks
Earlier checks summarized in `rq2_validation_summary.md` (missing values, label consistency, robustness, sensitivity).
Run each with `python <script>` from this folder:

| Script | Output |
|---|---|
| `data_quality.py` | `unknown_by_repo.csv`, `missing_resolved_by_repo.csv`, `data_quality_by_task.csv`, `resolved_path_by_task.csv` |
| `check_label_consistency.py` | `conflicting_labels.csv`, `absent_with_resolved_path.csv` |
| `analyze_tree_completeness.py` | `rq2_excluding_truncated.csv` (needs `specmine-official/data/repo_trees.parquet`) |
| `sensitivity_analysis.py` | `rq2_sensitivity.csv`, `rq2_sensitivity.png` |
| `visualize_missing.py` | `rq2_missing_values.png` |
| `visualize_robustness.py` | `rq2_robustness.png` (needs `specmine-official/data/repo_trees.parquet`) |

## Notes
- Defaults of `historical_validation.py` reproduce the report: `--seed 520`, `--per-repo-cap 5`, `--workers 4`, `--scale 1.0`.
  Use `--scale 0.1` for a quick test run (10% of the sample).
- Step 1 fetches live GitHub data and takes a while. If a repository was deleted or changed after our run, or a fetch fails, the counts can differ slightly from the report (we saw about 6% failed fetches).
- The Git validation uses stratified samples, so its shares are not overall accuracy.
- Running a script overwrites its output files in `results/`.