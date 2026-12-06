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

## Manual Validation

To check whether our automated PR classifications were accurate,
we conducted a manual validation using 100 PRs from the full
dataset.

### Sampling

We used stratified random sampling with a random seed of 42.
We selected 50 PRs classified as Spec + Code and 50 PRs
classified as Spec Only. The sample contained 100 unique PRs
across 66 repositories and four SDD tools.

We used an equal number of PRs from each classification so
that both categories were sufficiently represented in the
validation sample.

### Review Process

Vidhi and Isha maintained separate review files for the same
100 PRs. Vidhi's review was AI-assisted. The automated labels
were kept separate from the review files.

We examined the changed files of each PR on GitHub and checked
whether:

- The PR contained a qualifying specification change.
- The PR contained source-code changes outside the relevant
  specification directory.
- The available file list was sufficient to make a decision.

Each PR was assigned one of four classifications:

- Spec + Code
- Spec Only
- Ineligible
- Unclear

The detailed classification criteria are documented in
manual_validation/validation_protocol.md.

The original review files are preserved separately:

- manual_validation/vidhi_validation.csv
- manual_validation/isha_validation.csv

Disagreements were examined using the recorded file paths
and review notes. The reconciled classifications are stored
in consensus_validation.csv without modifying either
original review file.

### Inter-Rater Agreement

Before reconciliation, the two review files agreed on
89 out of 100 PRs.

| Metric | Result |
| --- | ---: |
| Total sampled PRs | 100 |
| Agreements | 89 |
| Disagreements | 11 |
| Percentage agreement | 89.00% |
| Cohen's kappa | 0.8106 |
| PRs with two conclusive binary classifications | 88 |
| Agreement among conclusive binary classifications | 100% |

All 11 disagreements involved a PR marked as Unclear in
Vidhi's review. There were no cases where one review
classified a PR as Spec + Code and the other classified
it as Spec Only.

### Reconciled Results

| Classification | Number of PRs |
| --- | ---: |
| Spec + Code | 47 |
| Spec Only | 48 |
| Ineligible | 4 |
| Unclear | 1 |
| Total | 100 |

The unresolved PR was carverauto/serviceradar#2630,
for which neither review could retrieve the changed-file list.

### Comparison with Automated Classifications

| Automated classification | Spec + Code | Spec Only | Ineligible | Unclear |
| --- | ---: | ---: | ---: | ---: |
| Spec + Code | 47 | 0 | 2 | 1 |
| Spec Only | 0 | 48 | 2 | 0 |

All 95 manually confirmed eligible PRs matched their
automated classifications.

| Metric | Result |
| --- | ---: |
| Eligible classification accuracy | 100.00% |
| End-to-end agreement | 95.96% |
| Eligibility error rate among determinate PRs | 4.04% |
| Validation coverage | 99.00% |

Eligible classification accuracy excludes ineligible and
unresolved PRs. End-to-end agreement includes eligibility
errors but excludes the unresolved PR.

### Population-Weighted Results

Since the validation sample contains an equal number of
PRs from both automated classifications, it does not directly
reflect the distribution of the full dataset.

The full dataset contains 4,849 Spec + Code PRs and
1,125 Spec Only PRs. We therefore assigned sampling weights
of 96.98 and 22.50, respectively.

| Metric | Unweighted | Population-weighted |
| --- | ---: | ---: |
| Eligible classification accuracy | 100.00% | 100.00% |
| End-to-end agreement | 95.96% | 95.93% |
| Eligibility error rate among determinate PRs | 4.04% | 4.07% |
| Validation coverage | 99.00% | 98.38% |

We also examined the effect of the unresolved PR.
If it were incorrectly classified, the weighted agreement
would be 94.38%. If it were correctly classified, the
weighted agreement would be 96.00%.

These are sensitivity bounds for the unresolved outcome,
not statistical confidence intervals.

### Eligibility Errors

The four ineligible PRs were:

- sampleXbro/agentsmesh#67
- rjmurillo/ai-agents#1611
- nyldn/claude-octopus#167
- basicmachines-co/basic-memory#298

All four were associated with Claude Code. The review
identified .claude/commands/spec.md as a command definition
or prompt rather than a requirements specification.

This suggests that filename-based specification detection
can include files that are not actual requirements
specifications.

We also encountered Haskell source files that were not
included in the code-extension criteria used in our
validation protocol. This illustrates a limitation of
extension-based source-code identification.

### Reproducing the Validation Analysis

Run the following commands from the root of the project
repository after installing the dependencies and generating
the full dataset classification results:

    python "RQ 1/manual_validation/create_consensus.py"
    python "RQ 1/manual_validation/validation_analysis.py"

The analysis reconstructs the automated labels using
results_full/classified_prs.csv. A separate automated
answer-key file is not required.

The original review files and sampled PR list are included
in the repository. The sample generation script is also
included, but it should not be run over the completed
review files because it creates the initial review templates.

### Validation Outputs

The generated CSV files are located in
manual_validation/results/:

- reviewer_agreement.csv
- reviewer_confusion_matrix.csv
- reviewer_classification_counts.csv
- reviewer_disagreements.csv
- automated_confusion_matrix.csv
- validation_metrics.csv
- class_metrics.csv
- weighted_validation_metrics.csv
- population_weights.csv
- weighted_outcomes.csv
- validation_errors.csv
- unresolved_cases.csv
- validation_comparison.csv

The generated figures are located in
manual_validation/results/figures/:

- reviewer_agreement.png
- automated_validation.png
- validation_summary.png

### Testing

We added 33 tests for the manual validation analysis.
These cover agreement calculations, Cohen's kappa,
consensus generation, duplicate and missing records,
classification metrics, population weighting, and
unresolved-case sensitivity.

Run the validation tests:

    python -m pytest "RQ 1/manual_validation/test_validation_analysis.py" -v

Run all RQ1 tests:

    python -m pytest "RQ 1" -v

All 67 RQ1 tests passed in our development environment,
including the existing classification, file analysis,
repository statistics, and bootstrap tests.

### Limitations

The manual validation sample contains only 100 PRs and
covers four of the ten tools represented in the full
dataset. Although all 95 eligible sampled PRs were
correctly classified, this does not establish perfect
classification accuracy across the full dataset.

The validation also depends on our operational definitions
of specification files and source-code extensions.
These criteria may not capture every valid specification
or programming language.

The review process included AI assistance, and the
GitHub file lists available during validation may differ
from those captured in the original dataset snapshot.

The population-weighted results are estimates based on
the stratified validation sample and should not be
interpreted as exact population error rates.

### Manual Validation Contributions

Vidhi:
- Stratified sample generation and validation protocol.
- AI-assisted PR review and evidence recording.
- Consensus generation and reviewer agreement analysis.
- Automated classification comparison.
- Population-weighted validation and sensitivity analysis.
- Validation scripts, statistical tables, figures, and tests.

Isha:
- Separate review of all 100 sampled PRs.
- Specification and source-code evidence recording.
- Detailed changed-file review for initially unclear PRs.
- Evidence supporting disagreement reconciliation.

Both original review files are retained to document
the individual contributions.
