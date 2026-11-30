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
