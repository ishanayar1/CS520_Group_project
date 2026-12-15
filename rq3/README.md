# RQ3: Specification–Code Co-Change by SDD Tool

## Research question

How does specification–code co-change behavior differ across SDD tools?

For each tool, we measure the share of specification-changing pull requests
(PRs) that also change implementation code. We use `touches_code` from
SpecMine's `pull_requests.parquet`, consistent with the RQ1 definition.

## Method

- Include PR records with `n_spec_files > 0`.
- Identify a PR using `(repo_name, pr_number)`, and count it once per tool.
- If an eligible PR is associated with multiple tools, include it in each
  associated tool's rate. The report counts these multi-tool PRs so the overlap
  is visible.
- Use `touches_code = 1` for Spec + Code and `touches_code = 0` for Spec Only.
- Report the number of eligible PRs and Spec + Code PRs, the co-change rate,
  and a 95% Wilson interval for each tool.
- If duplicate rows for the same PR and tool disagree on `touches_code`, follow
  RQ1 and classify the PR as Spec + Code if any row indicates a code change.
  Such conflicts are reported.

The rates are descriptive associations, not evidence that a tool causes a
difference. Sample sizes vary by tool, PRs may appear under multiple tools, and
the dataset may not represent all SDD usage. Wilson intervals treat PRs as
independent and do not account for repository-level clustering.

## Run

From the project root, install dependencies:

```bash
python3 -m pip install -r rq3/requirements.txt
```

Run on the curated dataset:

```bash
python3 rq3/analyze_tool_cochange.py \
  --data-dir specmine-official/data \
  --results-dir rq3/results \
  --dataset-label Curated
```

Run on a full dataset directory, if available:

```bash
python3 rq3/analyze_tool_cochange.py \
  --data-dir /path/to/specmine-full/data \
  --results-dir rq3/results_full \
  --dataset-label Full
```

## Outputs

- `classified_tool_prs.csv`: one record per unique tool/repository/PR, including
  the classification and whether that PR is associated with multiple tools.
- `summary_statistics.csv`: per-tool counts, rates, 95% Wilson intervals,
  multi-tool PR counts, and classification-conflict counts.
- `figures/co_change_by_tool.png`: per-tool co-change rates with sample sizes
  and 95% Wilson intervals.

## Curated dataset results

The current curated dataset produces these per-tool estimates:

| Tool | Eligible PRs | Spec + Code | Spec Only | Co-change rate (95% Wilson CI) |
|---|---:|---:|---:|---:|
| codex | 15 | 15 | 0 | 100.0% (79.6–100.0%) |
| cursor | 2 | 2 | 0 | 100.0% (34.2–100.0%) |
| opencode | 3 | 3 | 0 | 100.0% (43.8–100.0%) |
| trae | 3 | 3 | 0 | 100.0% (43.8–100.0%) |
| openspec | 3,520 | 2,921 | 599 | 83.0% (81.7–84.2%) |
| speckit | 1,481 | 1,175 | 306 | 79.3% (77.2–81.3%) |
| agent_os | 4 | 3 | 1 | 75.0% (30.1–95.4%) |
| claude_code | 67 | 50 | 17 | 74.6% (63.1–83.5%) |
| conductor | 49 | 36 | 13 | 73.5% (59.7–83.8%) |
| moai | 187 | 82 | 105 | 43.9% (36.9–51.0%) |

The tool-specific rates differ in this sample, with the largest groups
(`openspec` and `speckit`) both near 80%. Several tools have very small samples;
their 100% observed rates are especially uncertain and should not be read as
reliable rankings. The output also reports multi-tool PR counts and duplicate
classification conflicts; this run had no within-tool conflicts.

## Tests

```bash
python3 -m unittest discover -s rq3 -p 'test_*.py' -v
```

## Repository-Level Analysis

For the extended analysis of repository weighting, repository
concentration, repository-clustered bootstrap intervals, and
curated versus full dataset results, see
[Repository-Level Analysis](repository_analysis.md).

The repository-level analysis also includes:

- Leave-one-repository-out sensitivity.
- Dominant repository exclusion.
- Minimum repository activity thresholds.
- Repository-level co-change rate distributions.
- Cross-tool repository overlap.
- Shared-repository comparisons.
- Joint clustered bootstrap comparison of OpenSpec and Spec Kit.

The repository analysis documentation includes the methodology,
results, limitations, output descriptions, and reproduction
commands for both datasets.

The combined RQ3 test suite currently contains 122 passing tests.
