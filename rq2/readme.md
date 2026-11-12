# RQ2: Code Path Existence in OpenSpec Tasks

## Research Question

For OpenSpec specifications that explicitly reference code paths, how often do those paths exist in the repository?

We also compare path-existence rates between completed and incomplete OpenSpec tasks.

## Dataset

We use the SpecMine dataset, specifically:

- `openspec_code_refs.parquet` — Code paths referenced by OpenSpec tasks.
- `repo_trees.parquet` — Repository tree metadata.

Dataset source: https://github.com/shyamagarwal13/specmine-official

The code-reference dataset contains 30,435 references across 135 repositories.

## Methodology

Each code reference is classified using `exists_at_anchor`:

- `1`: The referenced code path exists at the recorded anchor commit.
- `0`: The referenced code path does not exist at that commit.
- Missing: The existence result is unknown.

The `task_done` column identifies whether the associated OpenSpec task is marked complete (`1`) or incomplete (`0`).

We calculate the path-existence rate separately for completed and incomplete tasks. References with unknown existence results are excluded from the rate denominator but retained in the dataset.

## Preliminary Results

| Task Status | Total References | Existing | Missing | Unknown | Existence Rate |
|---|---:|---:|---:|---:|---:|
| Incomplete | 5,125 | 3,716 | 828 | 581 | 81.78% |
| Completed | 25,310 | 22,797 | 1,951 | 562 | 92.12% |

References associated with completed tasks have a 10.34 percentage-point higher path-existence rate among records with known existence results.

## Scripts

- `inspect_data.py`: Explores the datasets and checks missing values and repository metadata.
- `analyze_refs.py`: Classifies code references and generates summary statistics.
- `existence_plot.py`: Generates a visualization comparing existence rates.
- `test_analysis.py`: Validates classification and summary calculations.

## Reproducing the Analysis

Install the required packages:

```bash
python3 -m pip install -r requirements.txt
```

Clone the SpecMine dataset repository into this directory:

```bash
git clone https://github.com/shyamagarwal13/specmine-official.git
```

Run the analysis:

```bash
python3 analyze_refs.py
python3 existence_plot.py
```

Run the tests:

```bash
python3 -m unittest test_analysis.py -v
```

## Results

Generated outputs are saved under `results/`:

- `classified_refs.csv`
- `summary_statistics.csv`
- `figures/existence_rates.png`

All seven initial automated tests passed.

## Limitations and Next Steps

- The analysis uses precomputed path-existence labels from SpecMine. Independent validation against historical Git commits is still needed.
- There are 1,143 references with unknown existence results.
- There are 3,024 references marked as existing but without a populated `resolved_path`.
- One repository with truncated tree metadata, `carverauto/serviceradar`, contributes 970 references.
- Path existence does not necessarily indicate that a task was implemented correctly.
- Future work includes independent Git validation, sensitivity analysis, and a machine learning experiment to examine factors associated with path existence.