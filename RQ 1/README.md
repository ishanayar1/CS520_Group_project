# RQ1 analysis

Run the existing curated dataset and the full dataset as separate analyses:

```bash
python file_analysis.py \
  --data-dir ../specmine-official/data \
  --full-data-dir /path/to/specmine-full/data
```

The existing dataset remains in `results/`; full-dataset outputs are written to
`results_full/`.

Along with the file-count tables and figures, the pipeline writes:

- `logistic_regression.csv`: PR-level logistic regression estimates. The
  primary outcome is whether `code_files > 0`, and the predictor is
  `log1p(spec_files)`. It reports odds ratios, 95% confidence intervals, and
  p-values with conventional and repository-clustered standard errors.
- `spec_count_sensitivity.csv`: code-change rates by specification-file-count
  band, for the curated, additional, and full cohorts when full data is run.

The regression sensitivity rows compare raw versus log-transformed
specification-file counts, the PR metadata `n_spec_files` count, and the
`touches_code` outcome label. `total_files` is not used as a predictor because
it includes code files and would leak outcome information. These regressions
measure association, not causation.

Install the RQ1 analysis dependencies with `pip install -r requirements.txt`.

## PR-level analysis

For RQ1, we wanted to see how often changes to specifications are accompanied by changes to implementation code in the same PR.

We first worked with the curated dataset and then extended the analysis to the full dataset to see if our findings were consistent.

### Datasets

- Curated: https://github.com/shyamagarwal13/specmine-official
- Full: https://zenodo.org/records/22102780

The two files needed for RQ1 are:
- `pull_requests.parquet`
- `pr_files.parquet`

### Classification

We filtered out PRs that did not modify any specification files and removed duplicate PRs using `repo_name` and `pr_number`.

The remaining PRs were classified into two categories:

- Spec + Code: PRs that modified both specification files and implementation code outside the tool's specification directory.
- Spec Only: PRs that modified specification files but did not modify implementation code outside the tool's specification directory.

If a PR was associated with multiple tools, we counted it only once. If any eligible tool record indicated a code change, we classified the PR as Spec + Code.

### Running the PR-level analysis

Run the following commands from the root of the project. Change the data paths depending on where the datasets are stored on your machine.

Curated dataset:

```bash
python "RQ 1/analyze_prs.py" \
  --data-dir "$HOME/Desktop/specmine-official/data" \
  --results-dir "RQ 1/results"
```

Full dataset:

```bash
python "RQ 1/analyze_prs.py" \
  --data-dir "$HOME/Desktop/specmine-full/data" \
  --results-dir "RQ 1/results_full"
```

To generate the graphs:

```bash
python "RQ 1/classification_plot.py" \
  --results-dir "RQ 1/results" \
  --dataset-label "Curated"

python "RQ 1/classification_plot.py" \
  --results-dir "RQ 1/results_full" \
  --dataset-label "Full"

python "RQ 1/dataset_comparison_plot.py"
```

### Results

| Metric | Curated | Full |
|---|---:|---:|
| Repositories | 229 | 581 |
| Total eligible PRs | 5318 | 5974 |
| Spec + Code | 4278 | 4849 |
| Spec Only | 1040 | 1125 |
| Spec + Code (%) | 80.44% | 81.17% |
| Spec Only (%) | 19.56% | 18.83% |

All 5318 eligible PRs from the curated dataset were also present in the full dataset, and none of their classifications changed.

The full dataset contained 656 additional eligible PRs, of which 571 (87.04%) were classified as Spec + Code.

The PR-level and file-level analyses also produced the same overall classification counts for both datasets.

## Additional statistical analysis

### Repository-level analysis

Since some repositories have significantly more PRs than others, we wanted to check whether our overall results were being influenced by a few large repositories.

We calculated the co-change rate for each repository and compared two rates:

- PR-weighted: Each PR is given equal weight.
- Repository-weighted: Each repository is given equal weight regardless of its number of PRs.

We also calculated the median, standard deviation, quartiles, IQR, and the number of repositories with different co-change rates.

```bash
python "RQ 1/repository_analysis.py" \
  --results-dir "RQ 1/results"

python "RQ 1/repository_analysis.py" \
  --results-dir "RQ 1/results_full"
```

| Metric | Curated | Full |
|---|---:|---:|
| PR-weighted rate | 80.44% | 81.17% |
| Repository-weighted rate | 81.98% | 84.21% |
| Median repository rate | 93.75% | 100% |
| Standard deviation | 26.77 pp | 30.15 pp |
| IQR | 22.22 pp | 16.67 pp |
| Repositories with 100% co-change | 96 | 380 |
| Repositories with 0% co-change | 9 | 46 |
| Repositories with only one eligible PR | 14 | 198 |

The repository-weighted rate was higher than the PR-weighted rate for both datasets. This suggests that the high co-change rate is not just due to repositories with a large number of PRs.

One thing to keep in mind is that 198 repositories in the full dataset only had one eligible PR. Their co-change rate can only be 0% or 100%, which may contribute to the high median.

### Confidence intervals

PRs from the same repository may follow similar development practices, so we did not want to assume that every PR was independent.

We used a repository-clustered bootstrap, where we sampled repositories with replacement instead of sampling individual PRs. For each sample, we recalculated both weighted rates.

We ran 10,000 iterations with a random seed of 42 and used the 2.5th and 97.5th percentiles to calculate the 95% confidence intervals.

```bash
python "RQ 1/bootstrap_analysis.py" \
  --results-dir "RQ 1/results" \
  --iterations 10000 --seed 42

python "RQ 1/bootstrap_analysis.py" \
  --results-dir "RQ 1/results_full" \
  --iterations 10000 --seed 42
```

| Dataset | Estimator | Rate | 95% CI |
|---|---|---:|---|
| Curated | PR-weighted | 80.44% | [73.20%, 86.24%] |
| Curated | Repository-weighted | 81.98% | [78.37%, 85.39%] |
| Full | PR-weighted | 81.17% | [74.84%, 86.40%] |
| Full | Repository-weighted | 84.21% | [81.77%, 86.61%] |

The confidence intervals were narrower for the full dataset. Even after accounting for repository clustering, the results suggest that co-changes are common in the dataset.

### Graphs

To generate the graphs for the additional statistical analysis:

```bash
python "RQ 1/repository_plots.py"
```

The graphs are saved in `results_full/figures/`.

## Files

| File | Description |
|---|---|
| `explore_data.py` | Initial exploration of the dataset |
| `analyze_prs.py` | PR filtering, classification and summary statistics |
| `classification_plot.py` | PR classification graph |
| `dataset_comparison_plot.py` | Comparison of curated, additional and full PRs |
| `repository_analysis.py` | Repository-level statistics |
| `bootstrap_analysis.py` | Repository-clustered confidence intervals |
| `repository_plots.py` | Graphs for the additional statistical analysis |
| `test_classification.py` | PR classification tests |
| `test_repository_statistics.py` | Repository statistics and bootstrap tests |

The results for the curated dataset are stored in `results/` and the results for the full dataset are stored in `results_full/`.

## Limitations

- The curated dataset is a subset of the full dataset, so they should not be treated as independent samples.
- Some repositories have very few eligible PRs.
- The bootstrap accounts for clustering but does not account for potential selection bias in the dataset.
- A specification and code change occurring in the same PR does not necessarily mean that the two changes are semantically consistent.

## Setup and testing

We used Python 3.13.5 for the analysis.

Install the dependencies:

```bash
python -m pip install -r "RQ 1/requirements.txt"
```

Run all RQ1 tests:

```bash
python -m pytest "RQ 1" -v
```

All 34 tests passed:
- 7 PR classification tests
- 8 file analysis and sensitivity tests
- 19 repository statistics and bootstrap tests
