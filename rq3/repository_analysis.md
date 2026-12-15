# RQ3: Repository-Level Analysis

## Research Question

How does specification-code co-change behavior differ across SDD tools?

This analysis extends the tool-level comparison by examining whether
repository representation, repository size, and within-repository
dependence influence the observed co-change rates.

## Datasets

We use both the curated and full SpecMine datasets.

| Dataset | Eligible tool-PR records | Tool-repository pairs | Tools |
|---|---:|---:|---:|
| Curated | 5,331 | 239 | 10 |
| Full | 5,987 | 591 | 10 |

A PR is eligible if n_spec_files > 0. Each PR is counted once per
tool using (tool, repo_name, pr_number) as the unique key.

PRs associated with multiple tools remain in each corresponding
tool group. The touches_code indicator determines whether an
eligible PR also changes implementation code outside the relevant
specification directory.

Duplicate records within a tool are combined using the maximum
touches_code value.

The repository-level classification was independently implemented
and cross-checked against the existing tool-level implementation.
Both implementations produced identical classifications for all
5,331 curated and 5,987 full tool-PR records.

This agreement verifies implementation consistency, rather than
the correctness of the original SpecMine labels.

## Methodology

### Repository-Level Statistics

For each tool-repository pair, we calculate:

- Number of eligible PRs.
- Number of Spec + Code PRs.
- Number of Spec Only PRs.
- Specification-code co-change rate.

We then summarize these statistics separately for each tool.

### PR-Weighted and Repository-Weighted Rates

The PR-weighted rate is calculated by dividing the total number
of Spec + Code PRs by the total number of eligible PRs for a tool.

The repository-weighted rate is calculated by taking the arithmetic
mean of the individual repository co-change rates for that tool.

The PR-weighted rate gives each eligible PR equal weight, while
the repository-weighted rate gives each repository equal weight.

Comparing these estimates helps identify whether repositories
with many PRs influence the overall tool-level results.

Repository weighting changes the unit of analysis. It does not
control for all differences between repositories or establish
a causal effect of tool choice.

### Repository Concentration

We measure repository concentration using:

- Number of repositories associated with each tool.
- Median and maximum eligible PR counts per repository.
- Number of repositories containing a single eligible PR.
- Share of eligible PRs from the largest repository.
- Share of eligible PRs from the three largest repositories.
- Herfindahl-Hirschman Index (HHI).
- Effective repository count.

HHI is calculated as the sum of squared repository PR shares.

The effective repository count is calculated as 1 / HHI.
It represents the equivalent number of equally represented
repositories based on the observed PR distribution.

This is a concentration measure, not a formal statistical
effective sample size.

### Repository-Clustered Bootstrap

PRs from the same repository may not be statistically independent.
To account for this dependence within each tool, we resample
entire repositories with replacement.

For each tool, we perform 10,000 bootstrap iterations using
random seed 42.

In each iteration, we calculate both the PR-weighted and
repository-weighted co-change rates.

The 2.5th and 97.5th percentiles of the bootstrap distributions
form the 95% percentile intervals.

We use the following repository coverage thresholds:

- At least 50 repositories: primary analysis.
- 20 to 49 repositories: exploratory analysis.
- Fewer than 20 repositories: descriptive results only.

These thresholds are pragmatic analysis decisions based on
repository coverage and are not guarantees of statistical validity.

The bootstrap intervals are calculated separately for each tool.
They do not directly test differences between tools or account
for cross-tool dependence in a joint comparison.

## Results

### Curated Dataset

| Tool | PRs | Repositories | PR-weighted (%) | Repo-weighted (%) |
|---|---:|---:|---:|---:|
| OpenSpec | 3,520 | 137 | 82.98 | 85.11 |
| Spec Kit | 1,481 | 81 | 79.34 | 79.47 |
| MoAI | 187 | 1 | 43.85 | 43.85 |
| Claude Code | 67 | 8 | 74.63 | 68.39 |
| Conductor | 49 | 4 | 73.47 | 80.88 |
| Codex | 15 | 2 | 100.00 | 100.00 |
| Agent OS | 4 | 2 | 75.00 | 50.00 |
| OpenCode | 3 | 1 | 100.00 | 100.00 |
| Trae | 3 | 2 | 100.00 | 100.00 |
| Cursor | 2 | 1 | 100.00 | 100.00 |

### Full Dataset

| Tool | PRs | Repositories | PR-weighted (%) | Repo-weighted (%) |
|---|---:|---:|---:|---:|
| OpenSpec | 3,846 | 315 | 83.31 | 85.30 |
| Spec Kit | 1,739 | 213 | 81.02 | 85.29 |
| MoAI | 187 | 1 | 43.85 | 43.85 |
| Claude Code | 94 | 27 | 73.40 | 67.18 |
| Conductor | 83 | 20 | 73.49 | 79.93 |
| Codex | 15 | 2 | 100.00 | 100.00 |
| Trae | 11 | 7 | 90.91 | 96.43 |
| Agent OS | 7 | 4 | 85.71 | 75.00 |
| OpenCode | 3 | 1 | 100.00 | 100.00 |
| Cursor | 2 | 1 | 100.00 | 100.00 |

### Bootstrap Results

| Dataset | Tool | Estimator | Rate (%) | 95% interval (%) |
|---|---|---|---:|---|
| Curated | OpenSpec | PR-weighted | 82.98 | 73.06-89.75 |
| Curated | OpenSpec | Repository-weighted | 85.11 | 81.09-88.61 |
| Curated | Spec Kit | PR-weighted | 79.34 | 70.67-86.32 |
| Curated | Spec Kit | Repository-weighted | 79.47 | 72.92-85.60 |
| Full | OpenSpec | PR-weighted | 83.31 | 74.40-89.50 |
| Full | OpenSpec | Repository-weighted | 85.30 | 82.13-88.30 |
| Full | Spec Kit | PR-weighted | 81.02 | 73.96-86.98 |
| Full | Spec Kit | Repository-weighted | 85.29 | 81.23-89.10 |
| Full | Claude Code | PR-weighted | 73.40 | 62.50-80.95 |
| Full | Claude Code | Repository-weighted | 67.18 | 49.56-83.05 |
| Full | Conductor | PR-weighted | 73.49 | 50.91-94.20 |
| Full | Conductor | Repository-weighted | 79.93 | 63.46-93.97 |

Claude Code and Conductor are exploratory analyses in the full
dataset due to their limited repository coverage.

## Discussion

### OpenSpec and Spec Kit

OpenSpec and Spec Kit have the largest numbers of eligible PRs
and repositories in both datasets.

In the full dataset, their PR-weighted co-change rates differ
by approximately 2.28 percentage points.

However, their repository-weighted rates are nearly identical
at 85.30% and 85.29%.

This indicates that the observed difference between the tools
depends on how repositories are weighted.

The same near-identical repository-weighted rates are not
observed in the curated dataset, where the difference is
approximately 5.64 percentage points.

Therefore, the magnitude of the observed difference also
depends on dataset coverage.

### Claude Code and Conductor

Claude Code's repository-weighted rate is approximately
6 percentage points lower than its PR-weighted rate in
both datasets.

Conductor shows the opposite pattern, with repository-weighted
rates approximately 6 to 7 percentage points higher.

These patterns remain directionally consistent across both
datasets, although the relatively small repository counts
and wide bootstrap intervals limit stronger conclusions.

### Repository Concentration

The full dataset contains 315 OpenSpec repositories and
213 Spec Kit repositories. However, their effective repository
counts are approximately 45.12 and 37.20 respectively.

Claude Code contains 27 repositories, but its effective
repository count is approximately 4.72.

This demonstrates that repository counts alone do not fully
describe how broadly PR activity is distributed across
repositories.

All 187 MoAI PRs originate from a single repository.
Its observed co-change rate of 43.85% therefore describes
that repository rather than a broad sample of MoAI users.

Similarly, the observed 100% rates for several smaller tools
are based on very limited numbers of PRs and repositories.

### Statistical Uncertainty

Repository-clustered intervals demonstrate the importance
of accounting for within-repository dependence.

For example, the curated OpenSpec PR-weighted Wilson interval
from the original tool-level analysis is approximately
81.7% to 84.2%.

The corresponding repository-clustered bootstrap interval
is substantially wider, at 73.06% to 89.75%.

The Wilson interval assumes independent PR observations,
whereas the clustered bootstrap resamples repositories.

Overlapping bootstrap intervals do not establish statistical
equivalence between tools. Formal comparisons require a
separate analysis of the differences between estimates.

## Threats to Validity

- Tool representation is highly imbalanced.
- PRs within repositories may be dependent.
- Some PRs and repositories are associated with multiple tools.
- Several tools have insufficient repository coverage for
  meaningful repository-level inference.
- Repository weighting does not control for project type,
  programming language, development practices, or other
  potential confounding variables.
- Repositories containing only one eligible PR receive the
  same weight as larger repositories in the repository-weighted
  estimator.
- The curated dataset is contained within the full dataset.
  They should not be treated as independent samples.
- Bootstrap intervals depend on the observed repository
  distribution and do not guarantee representativeness.
- The RQ1 manual validation identified potential specification
  eligibility errors involving Claude Code command files.
  These findings warrant caution when interpreting Claude Code
  results, but do not establish that all Claude Code records
  are incorrectly classified.
- The analysis measures observed associations and cannot
  establish that using a particular SDD tool causes a
  difference in co-change behavior.

## Reproduction

The analysis was developed and tested using Python 3.13.5.

From the project root, install the dependencies:

    python -m pip install -r rq3/requirements.txt

Set the paths to the curated and full dataset directories:

    CURATED_DATA=/path/to/specmine-official/data
    FULL_DATA=/path/to/specmine-full/data

Each directory must contain pull_requests.parquet.

Run the curated analysis:

    python rq3/repository_analysis.py \
      --data-dir "$CURATED_DATA" \
      --results-dir rq3/results

    python rq3/bootstrap_analysis.py \
      --results-dir rq3/results \
      --iterations 10000 \
      --seed 42

    python rq3/repository_plots.py \
      --results-dir rq3/results \
      --dataset-label Curated

Run the full analysis:

    python rq3/repository_analysis.py \
      --data-dir "$FULL_DATA" \
      --results-dir rq3/results_full

    python rq3/bootstrap_analysis.py \
      --results-dir rq3/results_full \
      --iterations 10000 \
      --seed 42

    python rq3/repository_plots.py \
      --results-dir rq3/results_full \
      --dataset-label Full

## Outputs

Each dataset results directory contains:

- tool_repository_statistics.csv
- tool_repository_summary.csv
- tool_bootstrap_confidence_intervals.csv

Each figures directory contains:

- repository_coverage.png
- repository_concentration.png
- repository_weighted_comparison.png
- repository_bootstrap_intervals.png

## Testing

Run the repository-level tests:

    python -m unittest discover \
      -s rq3 \
      -p 'test_repository_analysis.py' \
      -v

Run all RQ3 tests:

    python -m unittest discover \
      -s rq3 \
      -p 'test_*.py' \
      -v

All 46 original repository-level tests, 69 extended analysis
tests, and seven original tool-level tests passed, for a total
of 122 RQ3 tests.

The tests cover classification, repository aggregation,
weighted rates, concentration measures, bootstrap
reproducibility, invalid inputs, CSV generation, and
figure generation.

## Contributions

Vidhi Dave:

- Repository-level data analysis.
- PR-weighted and repository-weighted comparisons.
- Repository concentration analysis.
- Repository-clustered bootstrap analysis.
- Repository-level visualizations.
- Classification consistency checks.
- Automated tests and reproduction documentation.

The repository-level implementation was developed with
AI assistance and executed and tested in the local project
environment.


## Extended Repository Sensitivity Analysis

The repository-level analysis was extended to examine how
individual repositories, dominant repositories, repository
activity, and cross-tool repository overlap affect the
observed differences in specification-code co-change rates.

### Leave-One-Repository-Out Analysis

For each tool, we remove one repository at a time and
recalculate both weighted co-change rates.

We record the signed and absolute changes from the original
estimates and identify the repository whose removal produces
the largest absolute change.

Tools represented by only one repository cannot be evaluated
using this approach.

| Dataset | Tool | Maximum PR-weighted change (pp) | Maximum repo-weighted change (pp) |
|---|---|---:|---:|
| Curated | OpenSpec | 4.032 | 0.626 |
| Curated | Spec Kit | 2.645 | 0.993 |
| Full | OpenSpec | 3.689 | 0.272 |
| Full | Spec Kit | 2.290 | 0.402 |

For OpenSpec, liqiongyu/agentpack produces the largest
PR-weighted change in both datasets.

For Spec Kit, alonf/specrew produces the largest
PR-weighted change in both datasets.

The repository-weighted estimates are less sensitive to
the removal of an individual repository for these tools.

Smaller tool groups are substantially more sensitive.
For example, removing one repository changes Conductor's
PR-weighted rate by up to 23.406 percentage points in the
curated dataset and 11.355 percentage points in the full
dataset.

Agent OS also shows substantial sensitivity due to its
limited repository coverage.

### Dominant Repository Exclusion

We examine the influence of highly represented repositories
by excluding the largest one, three, five, and ten percent
of repositories for each tool.

Repositories are ranked by their eligible PR counts.
Ties are resolved alphabetically by repository name.
The largest ten percent is rounded up to a whole repository.

For each scenario, we calculate the remaining repository
and PR counts, both weighted rates, and their changes
relative to the original estimates.

The following table reports OpenSpec minus Spec Kit
differences in percentage points.

| Exclusion | Curated PR-weighted | Curated repo-weighted | Full PR-weighted | Full repo-weighted |
|---|---:|---:|---:|---:|
| None | 3.645 | 5.642 | 2.284 | 0.006 |
| Largest 1 | 4.079 | 5.705 | 2.429 | 0.001 |
| Largest 3 | 7.955 | 6.218 | 5.720 | 0.168 |
| Largest 5 | 5.485 | 5.771 | 3.391 | -0.064 |
| Largest 10% | 4.645 | 5.636 | 4.199 | -0.027 |

OpenSpec retains a higher observed PR-weighted rate than
Spec Kit across all tested exclusion scenarios.

However, the magnitude of the difference varies depending
on which repositories are excluded.

In the full dataset, the repository-weighted difference
remains within 0.168 percentage points of zero across all
dominant repository exclusion scenarios.

Excluding the largest ten percent also removes substantial
PR coverage. OpenSpec retains 1,312 of 3,846 PRs and Spec Kit
retains 719 of 1,739 PRs in the full dataset.

These scenarios are sensitivity checks rather than
alternative estimates that are necessarily more accurate.

### Minimum Repository Activity

Repository-weighted rates give equal weight to repositories
regardless of their number of eligible PRs.

To examine the influence of repositories with limited
activity, we repeat the analysis using minimum thresholds
of 1, 2, 5, 10, and 20 eligible PRs per repository.

The thresholds are applied separately to each tool.

| Minimum PRs | Curated PR-weighted difference (pp) | Curated repo-weighted difference (pp) | Full PR-weighted difference (pp) | Full repo-weighted difference (pp) |
|---|---:|---:|---:|---:|
| 1 | 3.645 | 5.642 | 2.284 | 0.006 |
| 2 | 3.661 | 6.254 | 2.449 | 0.372 |
| 5 | 3.396 | 3.995 | 2.985 | 2.591 |
| 10 | 3.794 | 6.614 | 3.794 | 6.614 |
| 20 | 2.787 | 3.187 | 2.787 | 3.187 |

In the full dataset, requiring at least ten eligible PRs
changes Spec Kit's repository-weighted rate from 85.291%
to 78.593%, a decrease of 6.698 percentage points.

OpenSpec's corresponding rate changes from 85.296% to
85.207%, a decrease of only 0.090 percentage points.

The repository-weighted difference therefore increases
from approximately zero to 6.614 percentage points.

At this threshold, 66 OpenSpec repositories and 41 Spec Kit
repositories remain.

The near-identical full-dataset repository-weighted rates
are consequently sensitive to the inclusion of repositories
with limited eligible PR activity.

The filtered subsets are not necessarily more representative.
Increasing the minimum activity threshold changes the
repository population being studied.

### Repository Rate Distributions

For each tool, we calculate the mean, median, standard
deviation, quartiles, interquartile range, and distribution
of repository-level co-change rates.

We also calculate the percentages of repositories with:

- No specification-code co-change.
- Complete specification-code co-change.
- Co-change rates of at least 80%.
- Exactly one eligible PR.

| Dataset | Tool | Median rate (%) | IQR (pp) | Complete co-change (%) | Single-PR repositories (%) |
|---|---|---:|---:|---:|---:|
| Curated | OpenSpec | 94.444 | 20.000 | 40.876 | 4.380 |
| Curated | Spec Kit | 92.308 | 25.000 | 43.210 | 4.938 |
| Full | OpenSpec | 100.000 | 16.026 | 62.857 | 30.476 |
| Full | Spec Kit | 100.000 | 13.793 | 69.014 | 33.803 |

Both primary tools have substantially more single-PR
repositories in the full dataset.

A repository with one eligible PR necessarily has a
co-change rate of either zero or 100%.

This contributes to the prevalence of extreme repository
rates and motivates the minimum activity sensitivity
analysis.

### Cross-Tool Repository Overlap

We calculate repository overlap for every unordered pair
of tools.

For each pair, we report the number of shared repositories,
the number of eligible PRs from those repositories for
each tool, and the Jaccard similarity.

Jaccard similarity is the number of shared repositories
divided by the number of repositories in the union.

OpenSpec and Spec Kit share only four repositories in
both datasets.

Their Jaccard similarity is 1.869% in the curated dataset
and 0.763% in the full dataset.

The shared repositories contain 33 OpenSpec and 18 Spec Kit
eligible tool-PR records.

| Repository | OpenSpec PRs | Spec Kit PRs | OpenSpec rate (%) | Spec Kit rate (%) | Difference (pp) |
|---|---:|---:|---:|---:|---:|
| baizhiheizi/quill | 2 | 4 | 100.000 | 75.000 | 25.000 |
| complytime/complyctl | 21 | 7 | 95.238 | 57.143 | 38.095 |
| ljquan/opentu | 6 | 6 | 100.000 | 100.000 | 0.000 |
| sillsdev/FieldWorks | 4 | 1 | 100.000 | 100.000 | 0.000 |

Across these four repositories, the mean within-repository
difference is approximately 15.774 percentage points and
the median difference is 12.500 percentage points.

The results are identical across the curated and full
datasets because the shared repository observations are
unchanged.

Due to the limited overlap and small PR counts, this
comparison is descriptive only.

The low overlap also indicates that most cross-tool
comparisons involve different repository populations.

### Joint Repository-Clustered Bootstrap

The original clustered bootstrap calculates uncertainty
intervals separately for each tool.

We extend this analysis by directly estimating uncertainty
in the difference between OpenSpec and Spec Kit.

We construct the union of repositories associated with
either tool and jointly resample repositories with
replacement.

When a shared repository is selected, its observations
for both tools are included together. This preserves
the repository-level dependence between tool groups.

For each bootstrap iteration, we calculate both weighted
rates for each tool and subtract the Spec Kit estimate
from the OpenSpec estimate.

We perform 10,000 iterations using random seed 42.
The 2.5th and 97.5th percentiles of the resulting
difference distributions form the 95% percentile intervals.

OpenSpec and Spec Kit are selected because they have
the largest PR and repository coverage.

| Dataset | Estimator | Difference (pp) | 95% interval (pp) |
|---|---|---:|---|
| Curated | PR-weighted | 3.645 | -8.353 to 14.717 |
| Curated | Repository-weighted | 5.642 | -1.525 to 13.053 |
| Full | PR-weighted | 2.284 | -8.796 to 11.971 |
| Full | Repository-weighted | 0.006 | -4.913 to 5.060 |

All 10,000 iterations are valid in both datasets.

All four confidence intervals contain zero.

The joint clustered bootstrap therefore does not provide
sufficient evidence of a statistically significant
difference between OpenSpec and Spec Kit at the 95%
confidence level under the chosen resampling approach.

This does not establish statistical equivalence or prove
that the tools have identical co-change behavior.

### Extended Analysis Conclusion

Observed specification-code co-change rates differ
across SDD tools, but their interpretation depends on
repository coverage, weighting, and concentration.

OpenSpec consistently has a higher observed PR-weighted
rate than Spec Kit across the tested sensitivity scenarios.

However, the repository-weighted difference depends on
dataset coverage and minimum repository activity.

The joint clustered bootstrap does not establish a
statistically significant difference between the two
primary tools.

Several smaller tools have insufficient repository
coverage for reliable cross-tool inference.

These findings suggest that tool-level rates should be
interpreted alongside repository-level statistics rather
than used as direct rankings of SDD tools.

### Additional Threats to Validity

- The sensitivity thresholds were selected during
  exploratory analysis and were not preregistered.
- Excluding dominant repositories changes the PR population.
- Minimum activity thresholds change the repository population.
- Repositories with few PRs have coarse rate estimates.
- The joint bootstrap assumes repositories are appropriate
  resampling units and does not model all possible
  dependencies between repositories.
- Shared-repository comparisons have very limited coverage.
- Repository overlap does not establish that the same
  developers, tasks, or development periods are compared.
- The analysis does not control for project characteristics
  or establish causal effects of tool choice.
- Failure to establish a significant difference should not
  be interpreted as evidence of equivalence.
- The sensitivity scenarios are descriptive checks and
  are not separate confirmatory hypothesis tests.

## Extended Analysis Reproduction

First run the repository-level reproduction commands
described above.

Then, from the project root, run the extended analysis
for both dataset result directories:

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

Generate the extended figures:

    python rq3/sensitivity_plots.py \
      --results-dir rq3/results \
      --dataset-label Curated

    python rq3/sensitivity_plots.py \
      --results-dir rq3/results_full \
      --dataset-label Full

### Extended Outputs

Each dataset results directory additionally contains:

- leave_one_repository_out.csv
- repository_influence_summary.csv
- dominant_repository_exclusion.csv
- minimum_activity_sensitivity.csv
- repository_distribution_summary.csv
- repository_rate_distribution.csv
- tool_repository_overlap.csv
- shared_repository_comparison.csv
- tool_difference_bootstrap.csv
- tool_difference_bootstrap_samples.csv

The additional figures are:

- repository_influence.png
- dominant_repository_sensitivity.png
- minimum_activity_sensitivity.png
- repository_rate_distribution.png
- tool_repository_overlap.png
- tool_difference_bootstrap.png

The bootstrap sample files retain the iteration-level
differences to support reproducibility and further inspection.

### Extended Testing

Run the extended analysis tests:

    python -m unittest discover \
      -s rq3 \
      -p 'test_extended_analysis.py' \
      -v

The 69 extended tests cover input validation, sensitivity
calculations, repository distributions, tool overlap,
joint bootstrap calculations, reproducibility, and
end-to-end output generation.

A regression test also checks that the repository overlap
plot works with read-only arrays returned by pandas.

All 69 extended tests and all 122 combined RQ3 tests
passed in the local environment.

### Additional Contributions

Vidhi Dave:

- Leave-one-repository-out sensitivity analysis.
- Dominant repository exclusion analysis.
- Minimum repository activity sensitivity analysis.
- Repository co-change rate distribution analysis.
- Cross-tool repository overlap analysis.
- Descriptive shared-repository comparisons.
- Joint repository-clustered bootstrap comparison.
- Extended sensitivity and statistical visualizations.
- Extended automated tests and replication documentation.

The extended implementation and documentation were
developed with AI assistance and executed and tested
in the local project environment.
