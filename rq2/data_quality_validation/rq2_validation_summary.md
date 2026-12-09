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

The underlying cause remains unconfirmed.

## 3. Internal Consistency Validation

We examined 29,292 references with known existence labels.

There were 1,089 repeated repository/commit/path combinations, but no combinations had conflicting existence labels.

Additionally, no references labeled as absent had a non-missing `resolved_path`.

These checks support internal consistency but do not independently establish historical correctness.

## 4. Repository-Tree Completeness

The repository-tree dataset contained 415 records, including 408 complete and seven truncated trees.

All 135 repositories represented in the RQ2 reference dataset had corresponding tree metadata.

Only one truncated repository, `carverauto/serviceradar`, contributed references to RQ2, accounting for 970 references.

## 5. Robustness Analysis

After excluding the truncated repository, the code-path existence rate increased from 81.78% to 82.48% for incomplete-task references and from 92.12% to 92.62% for completed-task references.

The difference remained approximately 10 percentage points, indicating that the main descriptive finding was not driven solely by the truncated repository.

## 6. Sensitivity to Missing Labels
We recomputed existence rates under three treatments of the 1,143 references with unknown labels: excluded (baseline), counted as absent, and counted as present. Completed tasks had higher rates in all three scenarios (baseline: 92.12% vs. 81.78%, a 10.34 pp gap; unknown as absent: 90.07% vs. 72.51%, 17.56 pp; unknown as present: 92.29% vs. 83.84%, 8.45 pp). The direction is stable, but the size of the gap depends on how missing labels are handled, because incomplete tasks have a higher unknown rate (11.34% vs. 2.22%).

## 7. Limitations and Remaining Work

The analysis uses existence labels supplied by SpecMine and has not independently verified historical Git objects.

The reasons for missing anchor commits and missing resolved-path metadata remain unconfirmed.

Future work includes examining the dataset-generation methodology, coordinating missing-value handling with the predictive analysis, and assessing whether the analysis can be extended to the full SpecMine release.