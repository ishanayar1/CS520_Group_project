# RQ2 missing-reference classification

This experiment tests whether task status and the written file path help flag missing OpenSpec references in held-out repositories. The dataset is `rq2/specmine-official/data/openspec_code_refs.parquet`, with one row per file reference. The positive class is missing (`exists_at_anchor == 0`). The experiment keeps outcomes of `0` and `1`.

| Dataset | References | Repositories | Present | Missing | Unknown |
| --- | ---: | ---: | ---: | ---: | ---: |
| Before filtering | 30,435 | 135 | 26,513 | 2,779 | 1,143 |
| After filtering | 29,292 | 133 | 26,513 | 2,779 | 0 |

## Features

- `task_done` is `1` for a checked-off task and `0` for an unchecked task.
- `path_length` counts characters in `code_path` as written.
- `folder_depth` counts the directory components before the filename. Parsing treats `/` and `\` as separators and skips root markers and `.` components.
- `extension` is the last suffix in lowercase (`.gz` for `archive.tar.gz`). Paths with no suffix use `[none]`.

The full models use all four features. Task-status-only logistic regression uses `task_done`. `repo_name` is used for grouping. The pipelines fit numeric scaling and, where applicable, one-hot extension encoding within each training fold. Every observed extension keeps its own category, including infrequent extensions. An extension unseen during training produces zeros in the extension columns.

## Models and evaluation

- Always present uses a constant missing-class score of zero.
- Both logistic regressions use `class_weight="balanced"`, `solver="lbfgs"`, and `max_iter=1000`.
- Random Forest uses 200 trees, `min_samples_leaf=10`, `class_weight="balanced"`, and `random_state=42`. The comparison uses this single configuration and scikit-learn defaults for the remaining settings.

The four runs share the five original `StratifiedGroupKFold` splits, regenerated in the filtered parquet row order with `shuffle=True` and seed `42`. The script checks for zero train–test repository overlap within each fold and exactly one test-fold assignment per eligible row. Each validation prediction comes from a pipeline trained on that fold's training repositories.

| Fold | Test repositories | Test references | Missing references |
| --- | ---: | ---: | ---: |
| 1 | 20 | 5,900 | 605 |
| 2 | 25 | 5,838 | 539 |
| 3 | 27 | 5,844 | 543 |
| 4 | 34 | 5,836 | 540 |
| 5 | 27 | 5,874 | 552 |

A reference is flagged when its missing-class score is at least `0.50`. Precision, recall, F1, balanced accuracy, and the confusion counts use those flags. Average precision and the precision–recall curves use the scores across cutoffs. The constant baseline has undefined precision because it flags zero rows. Its average precision equals the missing prevalence in the evaluated rows (9.49% overall).

## Reproduce

Use a Python environment with pandas, pyarrow, matplotlib, and scikit-learn. The run used Python 3.12.0, pandas 3.0.6, pyarrow 26.0.0, matplotlib 3.11.2, and scikit-learn 1.9.1. From the repository root, the following commands reuse the existing Python packages and install the missing dependencies into `.venv`.

```bash
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r rq2/requirements.txt scikit-learn==1.9.1
MPLCONFIGDIR=.venv/matplotlib .venv/bin/python -u 'rq2/ML model/logistic_regression.py'
```

## Outputs

- `results/model_comparison.csv` contains four pooled out-of-fold rows. The metrics are calculated over all held-out predictions together.
- `results/fold_metrics.csv` contains the same metrics for each held-out fold. A blank precision cell in either CSV indicates zero flags.
- `results/precision_recall_comparison.png` shows the full-model curves, average precision, overall missing prevalence, and each model's operating point at `0.50`.
- `results/confusion_matrices.png` shows the full-model counts at `0.50`, with actual classes on rows and predicted classes on columns. Both PNGs are 300 DPI.

The original logistic regression outputs are archived as `results/metrics.csv` and `results/precision_recall.png`. Both logistic regression runs reproduced the archived counts and metrics to the saved precision.


