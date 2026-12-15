# How Do Specifications Relate to Source Code in Spec-Driven Development?

CS 520 Final Project - Fall 2026
University of Massachusetts Amherst

**Team: Mine Workers**

- Vidhi Dave
- Hung-Ling Liu
- Nikhita Rapolu
- Isha Nayar

## Project Overview

For our final project, we worked on the SpecMine dataset from the MSR 2027 Mining Challenge. We wanted to understand how specifications and implementation code relate to each other in repositories that use spec-driven development (SDD) tools.

We looked at whether specifications and code are changed together, whether the code referenced in specifications actually exists, and whether these patterns differ across SDD tools.

Our project focuses on the following three research questions:

- **RQ1:** To what extent are specification changes accompanied by code changes in the same PR?
- **RQ2:** For OpenSpec specifications that explicitly reference code paths, how often does the referenced code exist in the repository?
- **RQ3:** How does specification–code co-change behavior differ across SDD tools?

This repository contains our analysis scripts, generated results, figures, automated tests, and manual validation records. The instructions below explain how to reproduce the results presented in our final report.

## Repository Structure

```text
CS520_Group_project/
├── README.md
├── RQ 1/
│   ├── README.md
│   ├── requirements.txt
│   ├── results/
│   ├── results_full/
│   ├── manual_validation/
│   └── Analysis scripts and tests
├── rq2/
│   ├── README.md
│   ├── requirements.txt
│   ├── results/
│   ├── data_quality_validation/
│   ├── ML model/
│   └── Analysis scripts and tests
└── rq3/
    ├── README.md
    ├── requirements.txt
    ├── repository_analysis.md
    ├── results/
    ├── results_full/
    └── Analysis scripts and tests
```

Each research question has its own README with more details about the methodology, scripts, results, and limitations.

- [RQ1 README](RQ%201/README.md)
- [RQ2 README](rq2/README.md)
- [RQ3 README](rq3/README.md)
- [RQ1 Manual Validation Protocol](RQ%201/manual_validation/validation_protocol.md)
- [RQ2 Data Validation Summary](rq2/data_quality_validation/rq2_validation_summary.md)
- [RQ3 Repository-Level Analysis](rq3/repository_analysis.md)

## 1. Setup

### Clone the repository

```bash
git clone https://github.com/ishanayar1/CS520_Group_project.git
cd CS520_Group_project
```

All commands in this README should be run from the project root unless stated otherwise.

### Install dependencies

We used Python 3.13.5 for RQ1 and RQ3 and Python 3.12.0 for the RQ2 machine learning analysis. Since the analyses were developed using slightly different package versions, we recommend using separate virtual environments.

#### RQ1 and RQ3

```bash
python3.13 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -r "RQ 1/requirements.txt"
python -m pip install -r rq3/requirements.txt

python -m pip check
```

The package versions used for these analyses are listed in the requirements files.

#### RQ2

Deactivate the previous virtual environment before creating the RQ2 environment.

```bash
deactivate

python3.12 -m venv .venv-rq2
source .venv-rq2/bin/activate

python -m pip install --upgrade pip

python -m pip install \
  pandas==3.0.6 \
  pyarrow==26.0.0 \
  matplotlib==3.11.2 \
  scikit-learn==1.9.1 \
  numpy scipy

python -m pip check
```

These are the documented package versions from our RQ2 machine learning experiments. The exact NumPy and SciPy versions were not recorded.

Git and internet access are also required for the historical validation in RQ2.

To switch back to the RQ1 and RQ3 environment:

```bash
deactivate
source .venv/bin/activate
```

To switch to the RQ2 environment:

```bash
deactivate
source .venv-rq2/bin/activate
```

## 2. Dataset

We used two releases of the July 2026 SpecMine dataset. We initially worked with the curated dataset and later extended RQ1 and RQ3 to the full dataset to check whether our findings remained consistent.

Dataset sources:

- MSR 2027 Mining Challenge: https://2027.msrconf.org/track/msr-2027-mining-challenge
- Curated dataset: https://github.com/shyamagarwal13/specmine-official
- Full dataset: https://zenodo.org/records/22102780

### Curated dataset

From the project root, run:

```bash
git clone https://github.com/shyamagarwal13/specmine-official.git
```

The curated dataset is a GitHub-mirrored sample of 500 repositories.

The files used in our analyses are:

```text
specmine-official/data/
├── pull_requests.parquet
├── pr_files.parquet
├── openspec_code_refs.parquet
├── openspec_artifact_files.parquet
└── repo_trees.parquet
```

If `openspec_artifact_files.parquet` is missing after cloning, it can be downloaded using:

```bash
curl -L \
  -o specmine-official/data/openspec_artifact_files.parquet \
  https://github.com/shyamagarwal13/specmine-official/raw/main/data/openspec_artifact_files.parquet
```

RQ2 expects the curated dataset to be located inside the project directory as shown above.

### Full dataset

Download the full dataset from:

https://zenodo.org/records/22102780

Extract the following files into a directory named `specmine-full/data/` or another location of your choice:

```text
specmine-full/data/
├── pull_requests.parquet
└── pr_files.parquet
```

These are the only two files needed from the full dataset for our analyses.

### Set the dataset paths

From the project root, run:

```bash
export CURATED_DATA="$PWD/specmine-official/data"
export FULL_DATA="$PWD/specmine-full/data"
```

If the datasets are stored somewhere else on your machine, change the paths accordingly. RQ2 still requires the curated dataset at the location described above.

For example:

```bash
export FULL_DATA="$HOME/Desktop/specmine-full/data"
```

Make sure the required files exist before running the analysis scripts:

```bash
ls "$CURATED_DATA/pull_requests.parquet"
ls "$CURATED_DATA/pr_files.parquet"
ls "$CURATED_DATA/openspec_code_refs.parquet"
ls "$CURATED_DATA/openspec_artifact_files.parquet"
ls "$FULL_DATA/pull_requests.parquet"
ls "$FULL_DATA/pr_files.parquet"
```

Some optional RQ2 checks also require `repo_trees.parquet`.

The downloaded datasets and virtual environments should not be committed to this repository.

### Dataset sizes

| Dataset | PR records | File-change records |
|---|---:|---:|
| Curated | 5,335 | 288,267 |
| Full | 5,992 | 348,141 |

After filtering and deduplication, we used the following samples:

| Analysis | Curated | Full |
|---|---:|---:|
| RQ1 eligible PRs | 5,318 | 5,974 |
| RQ1 repositories | 229 | 581 |
| RQ2 code references | 30,435 | Not used |
| RQ2 references with known labels | 29,292 | Not used |
| RQ3 tool-PR observations | 5,331 | 5,987 |

The number of observations differs between RQ1 and RQ3 because RQ1 counts each PR once, whereas RQ3 counts each PR once per associated SDD tool.

## 3. RQ1: Specification-Code Co-change

For RQ1, we wanted to see how often changes to specifications are accompanied by changes to implementation code in the same PR.

We filtered out PRs that did not contain a specification change (`n_spec_files > 0`) and removed duplicate PRs using the repository name and PR number.

We classified the remaining PRs into two categories:

- **Spec + Code:** The PR modifies specification files and at least one source code file outside the specification directory.
- **Spec Only:** The PR modifies specification files but does not modify source code outside the specification directory.

If a PR was associated with multiple tools, we counted it only once and retained the positive classification if any eligible tool record indicated a code change.

### 3.1 PR classification

Activate the RQ1/RQ3 environment:

```bash
source .venv/bin/activate
```

Run the classification on the curated dataset:

```bash
python "RQ 1/analyze_prs.py" \
  --data-dir "$CURATED_DATA" \
  --results-dir "RQ 1/results"
```

Run the classification on the full dataset:

```bash
python "RQ 1/analyze_prs.py" \
  --data-dir "$FULL_DATA" \
  --results-dir "RQ 1/results_full"
```

Generate the classification and dataset comparison figures:

```bash
python "RQ 1/classification_plot.py" \
  --results-dir "RQ 1/results" \
  --dataset-label Curated

python "RQ 1/classification_plot.py" \
  --results-dir "RQ 1/results_full" \
  --dataset-label Full

python "RQ 1/dataset_comparison_plot.py"
```

The results should be:

| Metric | Curated | Full |
|---|---:|---:|
| Eligible PRs | 5,318 | 5,974 |
| Repositories | 229 | 581 |
| Spec + Code | 4,278 | 4,849 |
| Spec Only | 1,040 | 1,125 |
| Spec + Code rate | 80.44% | 81.17% |

All 5,318 eligible PRs from the curated dataset were also present in the full dataset, and none of their classifications changed.

The full dataset contained 656 additional eligible PRs, of which 571 (87.04%) were classified as Spec + Code.

### 3.2 File-level analysis and logistic regression

We also analyzed the individual files changed in each PR to cross-check our classification and investigate whether PRs that modify more specification files are more likely to modify code.

Run the following from the project root:

```bash
(
  cd "RQ 1"

  python file_analysis.py \
    --data-dir "$CURATED_DATA" \
    --full-data-dir "$FULL_DATA"
)
```

This pipeline generates the file-level statistics, distributions, visualizations, logistic regression results, and sensitivity analyses.

The primary logistic regression uses `log1p(spec_files)` as the predictor and whether the PR contains code changes as the outcome.

We compared conventional standard errors with repository-clustered standard errors because PRs from the same repository may not be independent.

Our main regression results were:

| Model | Odds ratio | 95% CI | p-value |
|---|---:|---|---:|
| Full, conventional | 1.128 | [1.029, 1.236] | 0.0099 |
| Full, clustered | 1.128 | [0.894, 1.423] | 0.3089 |
| Curated, clustered | 1.127 | [0.871, 1.458] | 0.3643 |
| Additional PRs, clustered | 1.179 | [0.852, 1.629] | 0.3202 |
| Full, raw file count | 1.004 | [0.994, 1.013] | 0.4591 |
| Full, metadata count | 1.126 | [0.893, 1.420] | 0.3151 |

The association was no longer statistically significant after accounting for repository-level dependence.

### 3.3 Repository-level analysis

Since some repositories contributed significantly more PRs than others, we calculated both PR-weighted and repository-weighted co-change rates.

The PR-weighted rate gives equal weight to every PR, while the repository-weighted rate gives equal weight to every repository.

```bash
python "RQ 1/repository_analysis.py" \
  --results-dir "RQ 1/results"

python "RQ 1/repository_analysis.py" \
  --results-dir "RQ 1/results_full"
```

### 3.4 Confidence intervals

We used repository-clustered bootstrapping to account for dependence between PRs from the same repository. We sampled repositories with replacement and recalculated both weighted rates over 10,000 iterations using random seed 42.

```bash
python "RQ 1/bootstrap_analysis.py" \
  --results-dir "RQ 1/results" \
  --iterations 10000 \
  --seed 42

python "RQ 1/bootstrap_analysis.py" \
  --results-dir "RQ 1/results_full" \
  --iterations 10000 \
  --seed 42
```

Generate the figures:

```bash
python "RQ 1/repository_plots.py"
```

Our results were:

| Dataset | Estimator | Rate | 95% CI |
|---|---|---:|---|
| Curated | PR-weighted | 80.44% | [73.20%, 86.24%] |
| Curated | Repository-weighted | 81.98% | [78.37%, 85.39%] |
| Full | PR-weighted | 81.17% | [74.84%, 86.40%] |
| Full | Repository-weighted | 84.21% | [81.77%, 86.61%] |

The repository-weighted rates were higher than the PR-weighted rates for both datasets, suggesting that the high co-change rate was not solely driven by repositories with a large number of PRs.

### 3.5 Manual validation

To check the reliability of our automated classifications, we selected 100 PRs from the full dataset using stratified random sampling with seed 42.

We selected 50 PRs classified as Spec + Code and 50 classified as Spec Only. Vidhi and Isha maintained separate review files using the same validation protocol. Vidhi's review was AI-assisted.

Each PR was assigned one of four labels:

- Spec + Code
- Spec Only
- Ineligible
- Unclear

The sampled PRs and review records are included in `RQ 1/manual_validation/`:

- `validation_sample.csv`
- `vidhi_validation.csv`
- `isha_validation.csv`
- `consensus_validation.csv`
- `validation_protocol.md`

After generating the full-dataset classification results, run:

```bash
python "RQ 1/manual_validation/create_consensus.py"

python "RQ 1/manual_validation/validation_analysis.py"
```

These scripts reproduce the reconciled classifications, reviewer agreement, Cohen's kappa, classification accuracy, eligibility errors, and population-weighted estimates.

The automated classifications are reconstructed from `RQ 1/results_full/classified_prs.csv`, so a separate automated answer-key file is not required.

The original sampling script, `generate_sample.py`, is also included. It should only be run in a separate working copy if repeating the sampling process, since it creates initial review templates and may overwrite the completed review files.

Our validation results were:

| Metric | Result |
|---|---:|
| Sample size | 100 |
| Reviewer agreement | 89% |
| Cohen's kappa | 0.8106 |
| Confirmed eligible PRs | 95 |
| Ineligible PRs | 4 |
| Unresolved PRs | 1 |
| Eligible classification accuracy | 100% |
| End-to-end agreement | 95.96% |
| Population-weighted end-to-end agreement | 95.93% |

All 95 confirmed eligible PRs matched their automated classifications. However, we identified four eligibility errors involving Claude Code command files named `spec.md`, which were not actual requirements specifications.

These results apply to our validation sample and do not establish perfect classification accuracy across the entire dataset.

### 3.6 RQ1 output files

The curated results are stored in `RQ 1/results/`, the full results in `RQ 1/results_full/`, and the manual validation results in `RQ 1/manual_validation/results/`.

| Analysis | Output files |
|---|---|
| PR classification | `classified_prs.csv`, `summary_statistics.csv` |
| Dataset comparison | `results_full/dataset_comparison.csv` |
| File-level analysis | `file_statistics.csv`, `file_change_patterns.csv`, `pr_file_counts.csv`, `distribution_summary.csv` |
| Logistic regression | `logistic_regression.csv` |
| Specification-count sensitivity | `spec_count_sensitivity.csv` |
| Repository-level analysis | `repository_statistics.csv`, `repository_summary.csv` |
| Bootstrap confidence intervals | `bootstrap_confidence_intervals.csv` |
| Reviewer agreement | `manual_validation/results/reviewer_agreement.csv` |
| Validation accuracy | `manual_validation/results/validation_metrics.csv` |
| Classification confusion matrix | `manual_validation/results/automated_confusion_matrix.csv` |
| Population-weighted validation | `manual_validation/results/weighted_validation_metrics.csv` |
| Sampling weights | `manual_validation/results/population_weights.csv` |
| Eligibility errors | `manual_validation/results/validation_errors.csv` |

Additional figures and intermediate results are included in the corresponding results directories.

## 4. RQ2: Code Reference Validity and Prediction

For RQ2, we investigated whether the code paths referenced in OpenSpec tasks actually exist in the repository. We also wanted to see whether references in completed tasks were more likely to exist than references in incomplete tasks.

We used the curated dataset containing 30,435 code references from 135 repositories.

| Existence label | Number of references |
|---|---:|
| Present | 26,513 |
| Absent | 2,779 |
| Unknown | 1,143 |
| Total | 30,435 |

Our analysis consisted of three parts: descriptive analysis, historical Git validation and data-quality checks, and machine learning for missing-reference prediction.

Activate the RQ2 environment before running these scripts.

```bash
source .venv-rq2/bin/activate
```

### 4.1 Descriptive analysis

We used `exists_at_anchor` to determine whether a referenced path was labeled as existing at its recorded commit and `task_done` to determine whether its associated task was completed.

References with unknown existence labels were excluded when calculating the existence rates.

```bash
(
  cd rq2

  python analyze_refs.py
  python existence_plot.py
)
```

Our results were:

| Task status | References | Present | Absent | Unknown | Existence rate |
|---|---:|---:|---:|---:|---:|
| Incomplete | 5,125 | 3,716 | 828 | 581 | 81.78% |
| Completed | 25,310 | 22,797 | 1,951 | 562 | 92.12% |

The difference between completed and incomplete tasks was 10.34 percentage points.

The generated results are saved in `rq2/results/`:

- `classified_refs.csv`
- `summary_statistics.csv`
- `figures/existence_rates.png`

### 4.2 Historical Git validation

We wanted to check whether the existence labels provided by SpecMine matched the actual repository file trees.

We selected a stratified sample of 300 references using seed 520, with a maximum of five references per repository.

For each reference, we performed a shallow, blobless Git fetch at the recorded commit and used `git ls-tree` to obtain the file tree.

We used two matching rules:

- **Exact match:** The written path exists as a file in the repository tree.
- **Loose match:** The file name matches, or the written path is a suffix of a longer path in the tree.

Run the following commands:

```bash
(
  cd rq2/data_quality_validation

  python historical_validation.py --plan main
  python historical_validation.py --plan missing_resolved
  python historical_validation.py --plan label1_extra

  python summarize_validation.py
)
```

The default settings used by the historical validation script are:

- Random seed: 520
- Maximum references per repository: 5
- Workers: 4
- Sampling scale: 1.0

Of the original 300 references, 19 Git fetches failed and four references were not literal file paths, leaving 277 checked references.

Among the checked references with known labels:

- None of the 44 references labeled absent existed in Git.
- 73 of the 141 references labeled present matched the written path exactly (51.8%).
- Approximately 97% of the references labeled present matched under the loose matching rule.

These results showed that SpecMine's present labels often represent a looser match than the exact written path.

The historical validation requires internet access and may take some time. Since it depends on live GitHub repositories, some fetches may fail or produce different results when repeated.

The original validation results are included in the repository.

### 4.3 Repository-level analysis

We also examined whether the difference between completed and incomplete tasks was consistent across repositories.

```bash
(
  cd rq2/data_quality_validation

  python repo_level_analysis.py
)
```

Among the 99 repositories containing both completed and incomplete tasks:

- 49 had higher existence rates for completed tasks.
- 10 had equal existence rates.
- 40 had lower existence rates for completed tasks.

The median repository-level gap was zero. The Wilcoxon signed-rank test produced a p-value of 0.0176, and the repository-clustered bootstrap produced a 95% confidence interval of [5.77, 14.27] percentage points for the completion gap.

Removing the largest repository reduced the pooled gap from 10.34 to 8.60 percentage points.

### 4.4 Task-status sensitivity

We investigated whether the results depended on how a task was classified as completed.

```bash
(
  cd rq2/data_quality_validation

  python check_task_done_continuation.py
  python check_task_done_location.py
)
```

We compared three definitions of task completion:

| Task-status definition | Completion gap |
|---|---:|
| Original SpecMine definition | 10.34 pp |
| Whole checked bullet | 11.76 pp |
| Checkbox lines only | 19.71 pp |

The direction of the gap remained the same, but its size changed depending on the definition used.

These checks use line-based rules on the latest stored task text and are therefore approximate.

### 4.5 Unknown labels and ambiguous path matches

We also investigated the concentration of unknown labels and the reasons why some references labeled present did not match the written path exactly.

```bash
(
  cd rq2/data_quality_validation

  python investigate_unknown_labels.py
  python analyze_nonexact_matches.py
  python make_review_sheet.py
)
```

We found that unknown labels were concentrated in a small number of repositories. One repository accounted for 50.4% of the unknown labels, and the five largest contributors accounted for 90%.

Among 160 non-exact present references pooled across the validation rounds, 62.5% had one candidate file and 37.5% had multiple candidates.

We selected 40 ambiguous cases and manually reviewed every third case, resulting in 13 reviewed references. The recorded review results are available in:

```text
rq2/data_quality_validation/results/manual_review_13.csv
```

This manual review file is included so that the recorded findings can be inspected without repeating the review.

### 4.6 Additional data-quality checks

The following scripts were used for additional checks on missing labels, resolved paths, tree completeness, and robustness:

```bash
(
  cd rq2/data_quality_validation

  python data_quality.py
  python check_label_consistency.py
  python analyze_tree_completeness.py
  python sensitivity_analysis.py
  python visualize_missing.py
  python visualize_robustness.py
)
```

The tree completeness analysis and robustness visualization require `repo_trees.parquet`.

More details about these checks are available in [rq2_validation_summary.md](rq2/data_quality_validation/rq2_validation_summary.md).

### 4.7 Machine learning analysis

For the machine learning part of RQ2, we treated missing-reference detection as a binary classification problem.

We removed references with unknown existence labels, leaving 29,292 references across 133 repositories:

- 26,513 present references
- 2,779 absent references

We treated absent references as the positive class.

The four features used in our analysis were:

- Task completion status
- File path length
- Folder depth
- File extension

We compared four model configurations:

1. Always-present baseline
2. Logistic regression using task completion status only
3. Logistic regression using all four features
4. Random forest using all four features

Numerical features were standardized, and file extensions were one-hot encoded. Both logistic regression configurations and the random forest used balanced class weights. The random forest used 200 trees and a minimum leaf size of 10.

We used five-fold stratified group cross-validation with random seed 42, grouping observations by repository to prevent data leakage between the training and test sets.

We evaluated the models using pooled out-of-fold predictions and a classification threshold of 0.5.

Run the machine learning analysis from the project root:

```bash
python "rq2/ML model/logistic_regression.py"
```

Our results were:

| Model | Precision | Recall | F1 | Average precision | Balanced accuracy |
|---|---:|---:|---:|---:|---:|
| Always present | N/A | 0.000 | 0.000 | 0.095 | 0.500 |
| Logistic regression (task only) | 0.182 | 0.298 | 0.226 | 0.120 | 0.579 |
| Logistic regression (full) | 0.212 | 0.574 | 0.309 | 0.294 | 0.675 |
| Random forest (full) | 0.176 | 0.566 | 0.268 | 0.269 | 0.644 |

Adding file path features increased the recall of logistic regression from 29.79% to 57.43% and average precision from 0.120 to 0.294.

The full logistic regression model identified 1,596 of the 2,779 references labeled missing. However, its precision was only 21.16%, meaning that it also flagged many references labeled present.

We therefore consider the model useful for flagging references for further verification rather than automatically determining whether a reference is missing.

The generated outputs are saved in `rq2/ML model/results/`:

- `model_comparison.csv`
- `fold_metrics.csv`
- `precision_recall_comparison.png`
- `confusion_matrices.png`

The files `metrics.csv` and `precision_recall.png` are archived outputs from the earlier logistic regression experiment.

### 4.8 RQ2 output files

| Analysis | Output files |
|---|---|
| Existence rates | `rq2/results/summary_statistics.csv` |
| Classified references | `rq2/results/classified_refs.csv` |
| Historical Git validation | `historical_validation*.csv` |
| Pooled validation results | `validation_pooled_summary.csv` |
| Repository-level statistics | `repo_level_summary.csv`, `repo_level_per_repo.csv` |
| Unknown labels | `unknown_label_by_repo.csv` |
| Ambiguous path matches | `nonexact_ambiguity_summary.csv`, `nonexact_cases_for_review.csv` |
| Manual review | `manual_review_13.csv` |
| Task-status sensitivity | `task_done_continuation_summary.csv`, `task_done_location_summary.csv` |
| Additional sensitivity analysis | `rq2_sensitivity.csv`, `rq2_sensitivity.png` |
| Missing-value visualization | `rq2_missing_values.png` |
| Robustness visualization | `rq2_robustness.png` |
| Model comparison | `model_comparison.csv`, `fold_metrics.csv` |
| Precision-recall curves | `precision_recall_comparison.png` |
| Confusion matrices | `confusion_matrices.png` |

The historical validation and data-quality results are stored in `rq2/data_quality_validation/results/`. The machine learning results are stored in `rq2/ML model/results/`.

## 5. RQ3: Co-change Across SDD Tools

For RQ3, we wanted to see whether specification-code co-change behavior differed across SDD tools.

We used the same co-change definition as RQ1. However, instead of counting each PR only once, we counted each PR once per associated tool.

We analyzed ten SDD tools and calculated their co-change rates, Wilson confidence intervals, repository coverage, and repository-weighted rates.

### 5.1 Tool-level analysis

Activate the RQ1/RQ3 environment:

```bash
source .venv/bin/activate
```

Run the analysis on the curated dataset:

```bash
python rq3/analyze_tool_cochange.py \
  --data-dir "$CURATED_DATA" \
  --results-dir rq3/results \
  --dataset-label Curated
```

Run the analysis on the full dataset:

```bash
python rq3/analyze_tool_cochange.py \
  --data-dir "$FULL_DATA" \
  --results-dir rq3/results_full \
  --dataset-label Full
```

The curated dataset contained 5,331 eligible tool-PR observations, while the full dataset contained 5,987.

Our curated results were:

| Tool | Eligible PRs | Spec + Code | Co-change rate |
|---|---:|---:|---:|
| OpenSpec | 3,520 | 2,921 | 82.98% |
| Spec Kit | 1,481 | 1,175 | 79.34% |
| Claude Code | 67 | 50 | 74.63% |
| Conductor | 49 | 36 | 73.47% |
| MoAI | 187 | 82 | 43.85% |
| Codex | 15 | 15 | 100% |
| Agent OS | 4 | 3 | 75% |
| Trae | 3 | 3 | 100% |
| OpenCode | 3 | 3 | 100% |
| Cursor | 2 | 2 | 100% |

Although some tools had a 100% co-change rate, they were represented by very few PRs. We therefore did not treat these results as reliable rankings of the tools.

### 5.2 Repository-level analysis

We examined how many repositories contributed to each tool's results and whether the co-change rates were influenced by a few large repositories.

```bash
python rq3/repository_analysis.py \
  --data-dir "$CURATED_DATA" \
  --results-dir rq3/results

python rq3/repository_analysis.py \
  --data-dir "$FULL_DATA" \
  --results-dir rq3/results_full
```

This analysis generates repository coverage, concentration statistics, PR-weighted rates, and repository-weighted rates.

### 5.3 Repository-clustered bootstrap

As in RQ1, we used repository-clustered bootstrapping to account for dependence between PRs from the same repository.

We used 10,000 iterations with random seed 42.

```bash
python rq3/bootstrap_analysis.py \
  --results-dir rq3/results \
  --iterations 10000 \
  --seed 42

python rq3/bootstrap_analysis.py \
  --results-dir rq3/results_full \
  --iterations 10000 \
  --seed 42
```

Generate the figures:

```bash
python rq3/repository_plots.py \
  --results-dir rq3/results \
  --dataset-label Curated

python rq3/repository_plots.py \
  --results-dir rq3/results_full \
  --dataset-label Full
```

OpenSpec and Spec Kit had the broadest repository coverage in the full dataset, with 315 and 213 repositories respectively.

Their repository-weighted co-change rates were both approximately 85.3%.

| Tool | Full PR-weighted rate | Full repository-weighted rate |
|---|---:|---:|
| OpenSpec | 83.31% | 85.30% |
| Spec Kit | 81.02% | 85.29% |

The repository-weighted bootstrap intervals were [82.13%, 88.30%] for OpenSpec and [81.23%, 89.10%] for Spec Kit.

### 5.4 Additional sensitivity analysis

We extended our repository-level analysis to further investigate the effect of repository concentration, repository activity, and differences in repository coverage across tools.

The additional analyses included:

- Removing one repository at a time.
- Excluding the largest repositories.
- Applying minimum PR-count thresholds to repositories.
- Comparing repository-level co-change distributions.
- Examining repository overlap between tools.
- Comparing OpenSpec and Spec Kit using a joint repository-clustered bootstrap.

After completing the repository-level analysis, run:

```bash
for directory in rq3/results rq3/results_full; do

  python rq3/sensitivity_analysis.py \
    --results-dir "$directory"

  python rq3/distribution_analysis.py \
    --results-dir "$directory"

  python rq3/tool_comparison_bootstrap.py \
    --results-dir "$directory" \
    --iterations 10000 \
    --seed 42

done
```

Generate the additional figures:

```bash
python rq3/sensitivity_plots.py \
  --results-dir rq3/results \
  --dataset-label Curated

python rq3/sensitivity_plots.py \
  --results-dir rq3/results_full \
  --dataset-label Full
```

The joint bootstrap directly estimates the difference between OpenSpec and Spec Kit.

| Dataset | Estimator | Difference (pp) | 95% CI (pp) |
|---|---|---:|---|
| Curated | PR-weighted | 3.645 | [-8.353, 14.717] |
| Curated | Repository-weighted | 5.642 | [-1.525, 13.053] |
| Full | PR-weighted | 2.284 | [-8.796, 11.971] |
| Full | Repository-weighted | 0.006 | [-4.913, 5.060] |

All four confidence intervals contain zero. We therefore found insufficient statistical evidence of a difference between OpenSpec and Spec Kit after accounting for repository-level dependence.

This does not mean that the two tools are equivalent.

More details about these additional experiments can be found in [repository_analysis.md](rq3/repository_analysis.md).

### 5.5 RQ3 output files

The curated results are saved in `rq3/results/` and the full results in `rq3/results_full/`.

| Analysis | Output files |
|---|---|
| Tool-level classification | `classified_tool_prs.csv` |
| Tool-level statistics and Wilson intervals | `summary_statistics.csv` |
| Repository-level statistics | `tool_repository_statistics.csv`, `tool_repository_summary.csv` |
| Bootstrap confidence intervals | `tool_bootstrap_confidence_intervals.csv` |
| Repository influence | `leave_one_repository_out.csv`, `repository_influence_summary.csv` |
| Dominant repository exclusion | `dominant_repository_exclusion.csv` |
| Minimum activity sensitivity | `minimum_activity_sensitivity.csv` |
| Repository-level distributions | `repository_distribution_summary.csv`, `repository_rate_distribution.csv` |
| Repository overlap | `tool_repository_overlap.csv` |
| Shared-repository comparisons | `shared_repository_comparison.csv` |
| Joint bootstrap comparison | `tool_difference_bootstrap.csv`, `tool_difference_bootstrap_samples.csv` |

The corresponding figures are saved in the `figures/` directory of each dataset's results folder.

## 6. Reproducing the Tables and Figures in the Report

The following tables show where the results used in our final report can be found and which scripts generate them.

The tables in the report were formatted in LaTeX using the values from the generated CSV files. The figures were generated directly by our analysis and visualization scripts.

### Report tables

| Report table | Generating scripts | Source files |
|---|---|---|
| Table 1: RQ1 co-change rates and clustered confidence intervals | `RQ 1/repository_analysis.py`, `RQ 1/bootstrap_analysis.py` | `RQ 1/results/repository_summary.csv`, `RQ 1/results/bootstrap_confidence_intervals.csv`, and the corresponding files in `RQ 1/results_full/` |
| Table 2: RQ1 logistic regression and sensitivity analysis | `RQ 1/file_analysis.py`, which uses `statistical_analysis.py` | `RQ 1/results_full/logistic_regression.csv` |
| Table 3: RQ2 missing-reference prediction performance | `rq2/ML model/logistic_regression.py` | `rq2/ML model/results/model_comparison.csv` |
| Table 4: RQ3 co-change by tool, Wilson intervals, repository counts, and concentration | `rq3/analyze_tool_cochange.py`, `rq3/repository_analysis.py` | `rq3/results/summary_statistics.csv`, `rq3/results_full/tool_repository_summary.csv` |

### Report figures

| Report figure | Generating script | Figure file |
|---|---|---|
| Figure 1 (left): RQ1 dataset comparison | `RQ 1/dataset_comparison_plot.py` | `RQ 1/results_full/figures/dataset_comparison.png` |
| Figure 1 (right): RQ1 clustered confidence intervals | `RQ 1/repository_plots.py` | `RQ 1/results_full/figures/confidence_intervals.png` |
| Figure 2 (left): RQ2 precision-recall curves | `rq2/ML model/logistic_regression.py` | `rq2/ML model/results/precision_recall_comparison.png` |
| Figure 2 (right): RQ2 confusion matrices | `rq2/ML model/logistic_regression.py` | `rq2/ML model/results/confusion_matrices.png` |
| Figure 3 (left): RQ3 tool-level co-change rates | `rq3/analyze_tool_cochange.py` | `rq3/results/figures/co_change_by_tool.png` |
| Figure 3 (right): RQ3 weighted comparison | `rq3/repository_plots.py` | `rq3/results_full/figures/repository_weighted_comparison.png` |
| Figure 4 (left): RQ3 repository coverage | `rq3/repository_plots.py` | `rq3/results_full/figures/repository_coverage.png` |
| Figure 4 (right): RQ3 clustered bootstrap intervals | `rq3/repository_plots.py` | `rq3/results_full/figures/repository_bootstrap_intervals.png` |

### Other results discussed in the report

| Report result | Source |
|---|---|
| RQ1 curated and full classification counts | `RQ 1/results/summary_statistics.csv`, `RQ 1/results_full/summary_statistics.csv` |
| RQ1 additional PR comparison | `RQ 1/results_full/dataset_comparison.csv` |
| RQ1 manual validation and agreement | `RQ 1/manual_validation/results/` |
| RQ2 completion gap | `rq2/results/summary_statistics.csv` |
| RQ2 repository-level gap, Wilcoxon test, and bootstrap interval | `rq2/data_quality_validation/results/repo_level_summary.csv` |
| RQ2 exact and loose Git matches | `rq2/data_quality_validation/results/validation_pooled_summary.csv` |
| RQ2 ambiguous path analysis | `rq2/data_quality_validation/results/nonexact_ambiguity_summary.csv` |
| RQ2 manual review of 13 references | `rq2/data_quality_validation/results/manual_review_13.csv` |
| RQ2 alternative task-status definitions | `rq2/data_quality_validation/results/task_done_continuation_summary.csv`, `task_done_location_summary.csv` in the same directory |
| RQ2 unknown-label concentration | `rq2/data_quality_validation/results/unknown_label_by_repo.csv` |
| RQ3 repository-clustered confidence intervals | `rq3/results/tool_bootstrap_confidence_intervals.csv`, `rq3/results_full/tool_bootstrap_confidence_intervals.csv` |

The additional RQ3 joint bootstrap and sensitivity results are also included in the repository and documented in `rq3/repository_analysis.md`.

## 7. Running the Tests

We added automated tests throughout the project to check our classification logic, statistical calculations, data processing, and output generation.

### RQ1

Using the RQ1/RQ3 environment:

```bash
python -m pytest "RQ 1" -v
```

All 67 RQ1 tests passed in our development environment.

These include tests for PR classification, file-level analysis, repository statistics, bootstrap calculations, and manual validation.

To run only the manual validation tests:

```bash
python -m pytest "RQ 1/manual_validation/test_validation_analysis.py" -v
```

### RQ2

Using the RQ2 environment:

```bash
(
  cd rq2

  python -m unittest test_analysis.py -v
)
```

These tests check the reference classification and analysis logic.

### RQ3

Using the RQ1/RQ3 environment:

```bash
python -m unittest discover -s rq3 -p 'test_*.py' -v
```

All 122 RQ3 tests passed in our development environment.

These include tests for tool-level classification, repository aggregation, weighted rates, concentration measures, bootstrap calculations, sensitivity analysis, repository overlap, and figure generation.

## 8. Summary of Findings

### RQ1

We found that 81.17% of eligible specification-changing PRs in the full dataset also modify source code. This finding remained consistent across dataset releases and weighting schemes.

However, we did not find a statistically significant association between the number of specification files changed and co-change after accounting for repository-level dependence.

### RQ2

We found that 92.1% of references in completed tasks were labeled present compared with 81.8% in incomplete tasks.

Our Git validation showed that only about 52% of sampled references labeled present matched the written path exactly.

Adding file path features to logistic regression improved missing-reference detection recall from 29.79% to 57.43%. However, the low precision of 21.16% limits its use to flagging references for further verification.

### RQ3

We found that co-change rates varied across the ten SDD tools, ranging from 43.85% to 100% in the curated dataset.

However, many tools were represented by very few repositories. After accounting for repository-level dependence, we found insufficient statistical evidence of a difference between OpenSpec and Spec Kit.

## 9. Limitations and Reproducibility Notes

There are several limitations to keep in mind when reproducing or interpreting our results.

- The curated dataset is a subset of the full dataset, so we do not treat them as independent samples.
- PRs from the same repository may not be independent. We used repository-weighted estimates, clustered regression, and repository-clustered bootstrapping to address this.
- Specification-code co-change does not establish that the code correctly implements the specification.
- The existence of a referenced path does not establish that the corresponding task was implemented correctly.
- RQ1 manual validation covers only 100 sampled PRs and four SDD tools. The recorded review files are included, but repeating the review itself requires following the validation protocol.
- RQ2 historical validation depends on access to GitHub repositories and their historical commits. Fetch failures may cause the reproduced results to differ from our original results.
- RQ2 historical validation uses stratified samples, so the observed matching rates should not be interpreted as overall dataset accuracy.
- RQ2 contains 1,143 references with unknown existence labels, and the machine learning models use SpecMine's labels rather than independently verified labels for every reference.
- Several SDD tools in RQ3 have very limited repository coverage, making reliable comparisons difficult.
- Our findings describe associations and do not establish that a particular SDD tool causes better specification-code alignment.
- The scripts may overwrite existing result files. We recommend using a fresh clone when reproducing the experiments.
- Minor differences in figures may occur due to operating systems, package versions, fonts, and plotting backends.

We have included the original generated results and recorded manual validation files so that the results in our report can be inspected even if some historical GitHub data is no longer accessible.

## 10. References

Agarwal, S., Singhal, A., Breaux, T., and Vasilescu, B.
SpecMine: A Large-Scale Corpus of Spec-Driven Development Artifacts.
MSR 2027 Mining Challenge. arXiv:2608.25202.

- https://arxiv.org/abs/2608.25202
- https://github.com/shyamagarwal13/specmine-official
- https://zenodo.org/records/22102780
- https://2027.msrconf.org/track/msr-2027-mining-challenge

Additional references used in our analysis are listed in the final project report.

