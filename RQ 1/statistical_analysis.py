"""Logistic regression and sensitivity analyses for RQ1 file counts."""

from pathlib import Path
from typing import Sequence

import numpy as np
import pandas as pd
import statsmodels.api as sm

PR_KEYS = ["repo_name", "pr_number"]
REQUIRED_ANALYSIS_COLUMNS = [
    *PR_KEYS,
    "spec_files",
    "code_files",
    "n_spec_files",
]
REQUIRED_LABEL_COLUMNS = [*PR_KEYS, "touches_code"]
SPEC_FILE_BINS = [0, 2, 5, 10, float("inf")]
SPEC_FILE_BIN_LABELS = ["1-2", "3-5", "6-10", "11+"]


def _require_columns(
    frame: pd.DataFrame, required: Sequence[str], frame_name: str
) -> None:
    missing = sorted(set(required) - set(frame.columns))
    if missing:
        raise ValueError(f"{frame_name} is missing required columns: {missing}")


def _merge_code_labels(
    analysis: pd.DataFrame, prs: pd.DataFrame
) -> pd.DataFrame:
    _require_columns(analysis, REQUIRED_ANALYSIS_COLUMNS, "File analysis")
    _require_columns(prs, REQUIRED_LABEL_COLUMNS, "Pull requests")
    labels = (
        prs.groupby(PR_KEYS, as_index=False)
        .agg(touches_code=("touches_code", "max"))
    )
    merged = analysis.merge(
        labels, on=PR_KEYS, how="left", validate="one_to_one"
    )
    if merged["touches_code"].isna().any():
        raise ValueError("File analysis contains PRs without code labels.")
    if not merged["touches_code"].isin([0, 1, False, True]).all():
        raise ValueError("Unexpected value in touches_code.")
    return merged


def _fit_logistic(
    data: pd.DataFrame,
    *,
    dataset: str,
    model: str,
    outcome_name: str,
    outcome: pd.Series,
    predictor_name: str,
    predictor: pd.Series,
    standard_errors: str,
) -> list[dict[str, object]]:
    model_data = pd.DataFrame({
        "outcome": outcome,
        "predictor": predictor,
        "repo_name": data["repo_name"],
    }).dropna()
    model_data["outcome"] = model_data["outcome"].astype(int)
    if model_data["outcome"].nunique() != 2:
        raise ValueError(
            f"{dataset} {model} requires both outcome classes."
        )
    if model_data["predictor"].nunique() < 2:
        raise ValueError(
            f"{dataset} {model} requires variation in {predictor_name}."
        )

    design = sm.add_constant(
        model_data[["predictor"]].astype(float),
        has_constant="add",
    )
    fitted = sm.GLM(
        model_data["outcome"],
        design,
        family=sm.families.Binomial(),
    ).fit(
        cov_type=standard_errors,
        **(
            {"cov_kwds": {"groups": model_data["repo_name"]}}
            if standard_errors == "cluster"
            else {}
        ),
    )

    coefficient = float(fitted.params["predictor"])
    lower, upper = fitted.conf_int().loc["predictor"]
    return [{
        "dataset": dataset,
        "model": model,
        "outcome": outcome_name,
        "predictor": predictor_name,
        "n_prs": int(len(model_data)),
        "positive_outcomes": int(model_data["outcome"].sum()),
        "n_repositories": int(model_data["repo_name"].nunique()),
        "standard_errors": standard_errors,
        "coefficient": coefficient,
        "odds_ratio": float(np.exp(coefficient)),
        "ci_95_lower": float(np.exp(lower)),
        "ci_95_upper": float(np.exp(upper)),
        "p_value": float(fitted.pvalues["predictor"]),
    }]


def _analyze_dataset(
    data: pd.DataFrame, dataset: str
) -> tuple[list[dict[str, object]], pd.DataFrame]:
    if data.empty:
        raise ValueError(f"{dataset} cohort has no PRs.")

    code_changed = data["code_files"].gt(0).astype(int)
    rows = []
    rows.extend(_fit_logistic(
        data,
        dataset=dataset,
        model="primary_log1p_spec_files",
        outcome_name="code_files > 0",
        outcome=code_changed,
        predictor_name="log1p(spec_files)",
        predictor=np.log1p(data["spec_files"]),
        standard_errors="nonrobust",
    ))
    rows.extend(_fit_logistic(
        data,
        dataset=dataset,
        model="primary_log1p_spec_files",
        outcome_name="code_files > 0",
        outcome=code_changed,
        predictor_name="log1p(spec_files)",
        predictor=np.log1p(data["spec_files"]),
        standard_errors="cluster",
    ))
    rows.extend(_fit_logistic(
        data,
        dataset=dataset,
        model="raw_spec_files",
        outcome_name="code_files > 0",
        outcome=code_changed,
        predictor_name="spec_files",
        predictor=data["spec_files"],
        standard_errors="cluster",
    ))
    rows.extend(_fit_logistic(
        data,
        dataset=dataset,
        model="metadata_spec_file_count",
        outcome_name="code_files > 0",
        outcome=code_changed,
        predictor_name="log1p(n_spec_files)",
        predictor=np.log1p(data["n_spec_files"]),
        standard_errors="cluster",
    ))
    rows.extend(_fit_logistic(
        data,
        dataset=dataset,
        model="alternate_pr_code_label",
        outcome_name="touches_code",
        outcome=data["touches_code"],
        predictor_name="log1p(spec_files)",
        predictor=np.log1p(data["spec_files"]),
        standard_errors="cluster",
    ))

    binned = data.assign(
        spec_file_bin=pd.cut(
            data["spec_files"],
            bins=SPEC_FILE_BINS,
            labels=SPEC_FILE_BIN_LABELS,
            include_lowest=True,
        ),
        code_changed=code_changed,
    )
    rates = (
        binned.groupby("spec_file_bin", observed=True)
        .agg(
            n_prs=("code_changed", "size"),
            spec_plus_code=("code_changed", "sum"),
            spec_only=("code_changed", lambda values: int(values.eq(0).sum())),
        )
        .reset_index()
    )
    rates.insert(0, "dataset", dataset)
    rates["spec_plus_code_pct"] = (
        rates["spec_plus_code"].mul(100).div(rates["n_prs"])
    )
    return rows, rates


def run_sensitivity_analysis(
    curated_analysis: pd.DataFrame,
    curated_prs: pd.DataFrame,
    results_dir: Path,
    *,
    full_analysis: pd.DataFrame | None = None,
    full_prs: pd.DataFrame | None = None,
    full_results_dir: Path | None = None,
) -> None:
    """Write model estimates and binned-count checks without touching file outputs."""
    curated = _merge_code_labels(curated_analysis, curated_prs)
    curated_results, curated_rates = _analyze_dataset(curated, "Curated")
    results_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(curated_results).to_csv(
        results_dir / "logistic_regression.csv", index=False
    )
    curated_rates.to_csv(
        results_dir / "spec_count_sensitivity.csv", index=False
    )

    if full_analysis is None and full_prs is None:
        return
    if full_analysis is None or full_prs is None or full_results_dir is None:
        raise ValueError(
            "Full analysis, full PR labels, and full results directory "
            "must be provided together."
        )

    full = _merge_code_labels(full_analysis, full_prs)
    full_cohorts = full.merge(
        curated[PR_KEYS].assign(_curated=True),
        on=PR_KEYS,
        how="left",
        validate="one_to_one",
    )
    additional = full_cohorts.loc[full_cohorts["_curated"].isna()]
    cohort_frames = [
        ("Curated", full_cohorts.loc[full_cohorts["_curated"].notna()]),
        ("Additional PRs", additional),
        ("Full", full_cohorts),
    ]

    full_results = []
    full_rates = []
    for dataset, frame in cohort_frames:
        model_rows, rates = _analyze_dataset(frame, dataset)
        full_results.extend(model_rows)
        full_rates.append(rates)

    full_results_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(full_results).to_csv(
        full_results_dir / "logistic_regression.csv", index=False
    )
    pd.concat(full_rates, ignore_index=True).to_csv(
        full_results_dir / "spec_count_sensitivity.csv", index=False
    )
