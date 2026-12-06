from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from validation_analysis import (
    safe_divide,
    cohens_kappa,
    validate_reviews,
    reviewer_analysis,
    reconstruct_labels,
    validation_metrics,
    class_metrics,
    population_weights
)

from create_consensus import create_consensus

BASE_DIR = Path(__file__).resolve().parent


@pytest.fixture
def vidhi():
    return pd.read_csv(
        BASE_DIR / "vidhi_validation.csv",
        dtype=str,
        keep_default_na=False
    )


@pytest.fixture
def isha():
    return pd.read_csv(
        BASE_DIR / "isha_validation.csv",
        dtype=str,
        keep_default_na=False
    )


@pytest.fixture
def consensus(vidhi, isha):
    return create_consensus(vidhi, isha)


@pytest.fixture
def population():
    return pd.read_csv(
        BASE_DIR.parent / "results_full" / "classified_prs.csv",
        dtype=str,
        keep_default_na=False
    )


@pytest.fixture
def comparison(consensus, population):
    return reconstruct_labels(consensus, population)


def test_safe_divide():
    assert safe_divide(4, 2) == 2


def test_safe_divide_zero():
    assert np.isnan(safe_divide(1, 0))


def test_kappa_perfect_agreement():
    a = ["Spec + Code", "Spec Only"]
    assert cohens_kappa(a, a) == pytest.approx(1.0)


def test_kappa_complete_disagreement():
    a = ["Spec + Code", "Spec Only"]
    b = ["Spec Only", "Spec + Code"]

    assert cohens_kappa(a, b) == pytest.approx(-1.0)


def test_kappa_chance_agreement():
    a = ["A", "A", "B", "B"]
    b = ["A", "B", "A", "B"]

    assert cohens_kappa(a, b) == pytest.approx(0.0)


def test_kappa_empty():
    assert np.isnan(cohens_kappa([], []))


def test_kappa_single_category():
    assert np.isnan(cohens_kappa(["A", "A"], ["A", "A"]))


def test_kappa_different_lengths():
    with pytest.raises(ValueError):
        cohens_kappa(["A"], ["A", "B"])


def test_duplicate_sample_ids(vidhi):
    vidhi.loc[1, "sample_id"] = vidhi.loc[0, "sample_id"]

    with pytest.raises(ValueError):
        validate_reviews(vidhi, "manual_classification")


def test_duplicate_prs(vidhi):
    vidhi.loc[1, ["repo_name", "pr_number"]] = (
        vidhi.loc[0, ["repo_name", "pr_number"]].values
    )

    with pytest.raises(ValueError):
        validate_reviews(vidhi, "manual_classification")


def test_invalid_classification(vidhi):
    vidhi.loc[0, "manual_classification"] = "Invalid"

    with pytest.raises(ValueError):
        validate_reviews(vidhi, "manual_classification")


def test_missing_classification(vidhi):
    vidhi.loc[0, "manual_classification"] = ""

    with pytest.raises(ValueError):
        validate_reviews(vidhi, "manual_classification")


def test_missing_sample_identifier(vidhi):
    vidhi.loc[0, "repo_name"] = ""

    with pytest.raises(ValueError):
        validate_reviews(vidhi, "manual_classification")


def test_incomplete_sample(vidhi):
    with pytest.raises(ValueError):
        validate_reviews(
            vidhi.iloc[:-1],
            "manual_classification"
        )


def test_reviewer_sample_mismatch(vidhi, isha):
    isha.loc[0, "repo_name"] = "different/repository"

    with pytest.raises(ValueError):
        reviewer_analysis(vidhi, isha)


def test_reviewer_agreement(vidhi, isha):
    metrics, matrix, counts, disagreements = (
        reviewer_analysis(vidhi, isha)
    )

    overall = metrics.iloc[0]

    assert overall["sample_size"] == 100
    assert overall["agreements"] == 89
    assert overall["disagreements"] == 11
    assert overall["agreement_pct"] == pytest.approx(89.0)
    assert overall["cohens_kappa"] == pytest.approx(
        0.810639, abs=1e-6
    )

    assert matrix.to_numpy().sum() == 100
    assert len(disagreements) == 11


def test_conclusive_agreement(vidhi, isha):
    metrics, _, _, _ = reviewer_analysis(vidhi, isha)

    conclusive = metrics.iloc[1]

    assert conclusive["sample_size"] == 88
    assert conclusive["agreements"] == 88
    assert conclusive["disagreements"] == 0
    assert conclusive["agreement_pct"] == 100
    assert conclusive["cohens_kappa"] == pytest.approx(1.0)


def test_consensus_counts(consensus):
    counts = consensus["consensus_classification"].value_counts()

    assert counts["Spec + Code"] == 47
    assert counts["Spec Only"] == 48
    assert counts["Ineligible"] == 4
    assert counts["Unclear"] == 1


def test_consensus_resolution_status(consensus):
    counts = consensus["resolution_status"].value_counts()

    assert counts["Agreement"] == 88
    assert counts["Reconciled"] == 11
    assert counts["Unresolved"] == 1


def test_consensus_preserves_original_reviews(
    consensus, vidhi, isha
):
    v = vidhi.set_index("sample_id")["manual_classification"]
    i = isha.set_index("sample_id")["manual_classification"]
    c = consensus.set_index("sample_id")

    assert c["vidhi_classification"].eq(v).all()
    assert c["isha_classification"].eq(i).all()


def test_consensus_rejects_unrecorded_disagreement(vidhi, isha):
    sample_id = vidhi.loc[
        vidhi["manual_classification"].eq("Spec + Code"),
        "sample_id"
    ].iloc[0]

    isha.loc[
        isha["sample_id"].eq(sample_id),
        "manual_classification"
    ] = "Spec Only"

    with pytest.raises(ValueError):
        create_consensus(vidhi, isha)


def test_reconstructed_sample(comparison):
    counts = comparison["automated_classification"].value_counts()

    assert len(comparison) == 100
    assert counts["Spec + Code"] == 50
    assert counts["Spec Only"] == 50


def test_missing_population_pr(consensus, population):
    row = consensus.iloc[0]

    mask = (
        population["repo_name"].eq(row["repo_name"])
        & population["pr_number"].eq(row["pr_number"])
    )

    with pytest.raises(ValueError):
        reconstruct_labels(consensus, population.loc[~mask])


def test_duplicate_population_pr(consensus, population):
    duplicate = pd.concat(
        [population, population.iloc[[0]]],
        ignore_index=True
    )

    with pytest.raises(ValueError):
        reconstruct_labels(consensus, duplicate)


def test_validation_accuracy(comparison):
    metrics = validation_metrics(comparison).set_index("metric")

    assert metrics.loc[
        "Eligible classification accuracy", "percentage"
    ] == pytest.approx(100.0)

    assert metrics.loc[
        "End-to-end agreement", "percentage"
    ] == pytest.approx(95 / 99 * 100)


def test_validation_coverage(comparison):
    metrics = validation_metrics(comparison).set_index("metric")

    assert metrics.loc[
        "Validation coverage", "percentage"
    ] == pytest.approx(99.0)

    assert metrics.loc[
        "Unresolved proportion", "percentage"
    ] == pytest.approx(1.0)


def test_classification_metrics(comparison):
    metrics = class_metrics(comparison)

    assert metrics["support"].sum() == 95
    assert metrics["true_positive"].sum() == 95
    assert metrics["false_positive"].sum() == 0
    assert metrics["false_negative"].sum() == 0

    assert metrics["precision"].eq(1.0).all()
    assert metrics["recall"].eq(1.0).all()
    assert metrics["f1"].eq(1.0).all()


def test_population_weights(comparison, population):
    weights, table = population_weights(
        comparison, population
    )

    assert weights.sum() == pytest.approx(5974)

    assert table.loc[
        "Spec + Code", "weight"
    ] == pytest.approx(96.98)

    assert table.loc[
        "Spec Only", "weight"
    ] == pytest.approx(22.50)


def test_weighted_accuracy(comparison, population):
    weights, _ = population_weights(comparison, population)

    metrics = validation_metrics(
        comparison, weights
    ).set_index("metric")

    assert metrics.loc[
        "Eligible classification accuracy", "percentage"
    ] == pytest.approx(100.0)

    assert metrics.loc[
        "End-to-end agreement", "percentage"
    ] == pytest.approx(95.933994, abs=1e-6)


def test_weighted_sensitivity(comparison, population):
    weights, _ = population_weights(comparison, population)

    metrics = validation_metrics(
        comparison, weights
    ).set_index("metric")

    assert metrics.loc[
        "Unresolved assumed incorrect", "percentage"
    ] == pytest.approx(94.376632, abs=1e-6)

    assert metrics.loc[
        "Unresolved assumed correct", "percentage"
    ] == pytest.approx(96.0)


def test_eligibility_errors(comparison):
    errors = comparison.loc[
        comparison["consensus_classification"].eq("Ineligible")
    ]

    assert len(errors) == 4
    assert errors["tools"].eq("claude_code").all()


def test_unresolved_case(comparison):
    unresolved = comparison.loc[
        comparison["consensus_classification"].eq("Unclear")
    ]

    assert len(unresolved) == 1
    assert unresolved.iloc[0]["sample_id"] == "MV-053"


def test_synthetic_classification_error():
    df = pd.DataFrame({
        "automated_classification": [
            "Spec + Code", "Spec + Code",
            "Spec Only", "Spec Only"
        ],
        "consensus_classification": [
            "Spec + Code", "Spec Only",
            "Spec Only", "Ineligible"
        ]
    })

    metrics = validation_metrics(df).set_index("metric")
    classes = class_metrics(df).set_index("classification")

    assert metrics.loc[
        "Eligible classification accuracy", "percentage"
    ] == pytest.approx(2 / 3 * 100)

    assert metrics.loc[
        "End-to-end agreement", "percentage"
    ] == pytest.approx(50.0)

    assert classes.loc[
        "Spec + Code", "precision"
    ] == pytest.approx(0.5)

    assert classes.loc[
        "Spec Only", "recall"
    ] == pytest.approx(0.5)
