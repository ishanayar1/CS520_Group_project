from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent
POPULATION_PATH = BASE_DIR.parent / "results_full" / "classified_prs.csv"
RESULTS_DIR = BASE_DIR / "results"
FIGURES_DIR = RESULTS_DIR / "figures"

KEYS = ["sample_id", "repo_name", "pr_number"]
PR_KEYS = ["repo_name", "pr_number"]

VALID_LABELS = ["Spec + Code", "Spec Only"]
ALL_LABELS = VALID_LABELS + ["Ineligible", "Unclear"]


def read_csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def safe_divide(numerator, denominator):
    return numerator / denominator if denominator else float("nan")


def validate_reviews(df, label_column):
    if len(df) != 100:
        raise ValueError("Expected 100 sampled PRs.")

    if df[KEYS].eq("").any().any():
        raise ValueError("Missing sample identifiers.")

    if not df["sample_id"].is_unique:
        raise ValueError("Duplicate sample IDs.")

    if df.duplicated(PR_KEYS).any():
        raise ValueError("Duplicate PRs.")

    if not df[label_column].isin(ALL_LABELS).all():
        raise ValueError("Invalid or missing classification.")


def cohens_kappa(a, b):
    if len(a) != len(b):
        raise ValueError("Reviewer lengths differ.")

    if len(a) == 0:
        return float("nan")

    a = np.asarray(a)
    b = np.asarray(b)

    observed = np.mean(a == b)
    labels = set(a) | set(b)

    expected = sum(
        np.mean(a == label) * np.mean(b == label)
        for label in labels
    )

    return safe_divide(observed - expected, 1 - expected)


def reviewer_analysis(vidhi, isha):
    validate_reviews(vidhi, "manual_classification")
    validate_reviews(isha, "manual_classification")

    merged = vidhi.merge(
        isha,
        on=KEYS,
        suffixes=("_vidhi", "_isha"),
        validate="one_to_one"
    )

    if len(merged) != 100:
        raise ValueError("Reviewer samples do not match.")

    a = merged["manual_classification_vidhi"]
    b = merged["manual_classification_isha"]

    conclusive = a.isin(VALID_LABELS) & b.isin(VALID_LABELS)

    rows = []

    for name, mask in [
        ("All reviews", pd.Series(True, index=merged.index)),
        ("Conclusive reviews", conclusive)
    ]:
        x = a[mask]
        y = b[mask]

        rows.append({
            "scope": name,
            "sample_size": len(x),
            "agreements": int(x.eq(y).sum()),
            "disagreements": int(x.ne(y).sum()),
            "agreement_pct": 100 * safe_divide(x.eq(y).sum(), len(x)),
            "cohens_kappa": cohens_kappa(x, y)
        })

    metrics = pd.DataFrame(rows)

    matrix = pd.crosstab(a, b).reindex(
        index=ALL_LABELS,
        columns=ALL_LABELS,
        fill_value=0
    )

    matrix.index.name = "Vidhi"
    matrix.columns.name = "Isha"

    counts = pd.DataFrame({
        "Vidhi": a.value_counts(),
        "Isha": b.value_counts()
    }).reindex(ALL_LABELS).fillna(0).astype(int)

    disagreements = merged.loc[a.ne(b)].copy()

    return metrics, matrix, counts, disagreements


def reconstruct_labels(consensus, population):
    validate_reviews(consensus, "consensus_classification")

    if population.duplicated(PR_KEYS).any():
        raise ValueError("Duplicate PRs in population.")

    if not population["classification"].isin(VALID_LABELS).all():
        raise ValueError("Invalid population classifications.")

    labels = population[
        PR_KEYS + ["classification"]
    ].rename(columns={
        "classification": "automated_classification"
    })

    merged = consensus.merge(
        labels,
        on=PR_KEYS,
        validate="one_to_one"
    )

    if len(merged) != len(consensus):
        raise ValueError("Sample PR missing from population.")

    counts = merged["automated_classification"].value_counts()

    if any(counts.get(label, 0) != 50 for label in VALID_LABELS):
        raise ValueError("Expected 50 sampled PRs per automated class.")

    return merged


def validation_metrics(df, weights=None):
    a = df["automated_classification"]
    c = df["consensus_classification"]

    if weights is None:
        weights = pd.Series(1.0, index=df.index)

    eligible = c.isin(VALID_LABELS)
    determinate = c.ne("Unclear")
    correct = a.eq(c)
    ineligible = c.eq("Ineligible")
    unclear = c.eq("Unclear")

    total = weights.sum()

    definitions = [
        (
            "Eligible classification accuracy",
            weights[eligible & correct].sum(),
            weights[eligible].sum()
        ),
        (
            "End-to-end agreement",
            weights[determinate & correct].sum(),
            weights[determinate].sum()
        ),
        (
            "Eligibility error rate among determinate",
            weights[ineligible].sum(),
            weights[determinate].sum()
        ),
        (
            "Validation coverage",
            weights[determinate].sum(),
            total
        ),
        (
            "Unresolved proportion",
            weights[unclear].sum(),
            total
        ),
        (
            "Eligibility error proportion",
            weights[ineligible].sum(),
            total
        ),
        (
            "Unresolved assumed incorrect",
            weights[correct].sum(),
            total
        ),
        (
            "Unresolved assumed correct",
            weights[correct | unclear].sum(),
            total
        )
    ]

    return pd.DataFrame([
        {
            "metric": name,
            "numerator": numerator,
            "denominator": denominator,
            "percentage": 100 * safe_divide(numerator, denominator)
        }
        for name, numerator, denominator in definitions
    ])


def class_metrics(df):
    a = df["automated_classification"]
    c = df["consensus_classification"]

    eligible = c.isin(VALID_LABELS)

    rows = []

    for label in VALID_LABELS:
        tp = int((eligible & a.eq(label) & c.eq(label)).sum())
        fp = int((eligible & a.eq(label) & c.ne(label)).sum())
        fn = int((eligible & a.ne(label) & c.eq(label)).sum())

        rows.append({
            "classification": label,
            "support": int((eligible & c.eq(label)).sum()),
            "true_positive": tp,
            "false_positive": fp,
            "false_negative": fn,
            "precision": safe_divide(tp, tp + fp),
            "recall": safe_divide(tp, tp + fn),
            "f1": safe_divide(2 * tp, 2 * tp + fp + fn)
        })

    return pd.DataFrame(rows)


def population_weights(df, population):
    population_counts = population["classification"].value_counts()
    sample_counts = df["automated_classification"].value_counts()

    if any(sample_counts.get(label, 0) == 0 for label in VALID_LABELS):
        raise ValueError("Missing sample stratum.")

    stratum_weights = population_counts / sample_counts

    weights = df["automated_classification"].map(stratum_weights)

    if weights.isna().any():
        raise ValueError("Missing population weights.")

    if not np.isclose(weights.sum(), len(population)):
        raise ValueError("Weights do not sum to population size.")

    table = pd.DataFrame({
        "population_count": population_counts,
        "sample_count": sample_counts,
        "weight": stratum_weights
    })

    return weights, table


def plot_matrix(matrix, title, xlabel, ylabel, output):
    values = matrix.to_numpy()

    fig, ax = plt.subplots(figsize=(8, 5))

    image = ax.imshow(values, cmap="Greens", vmin=0)

    ax.set_xticks(range(len(matrix.columns)))
    ax.set_xticklabels(matrix.columns, rotation=20, ha="right")

    ax.set_yticks(range(len(matrix.index)))
    ax.set_yticklabels(matrix.index)

    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            value = values[i, j]

            ax.text(
                j, i, str(value),
                ha="center",
                va="center",
                fontsize=13,
                color="white" if value > values.max() / 2 else "black"
            )

    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)

    fig.colorbar(image, ax=ax, label="Number of PRs")
    fig.tight_layout()
    fig.savefig(output, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_summary(df, output):
    counts = df["consensus_classification"].value_counts().reindex(
        ALL_LABELS, fill_value=0
    )

    colors = ["#16856B", "#E8AA4D", "#B96B6B", "#9CA3AF"]

    fig, ax = plt.subplots(figsize=(9, 4.5))

    bars = ax.barh(counts.index, counts.values, color=colors)

    ax.bar_label(bars, padding=5)
    ax.set_xlim(0, max(counts.values) * 1.2)
    ax.invert_yaxis()
    ax.set_xlabel("Number of sampled PRs")
    ax.set_title("Manual Validation Consensus (n=100)")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    fig.savefig(output, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    RESULTS_DIR.mkdir(exist_ok=True)
    FIGURES_DIR.mkdir(exist_ok=True)

    vidhi = read_csv(BASE_DIR / "vidhi_validation.csv")
    isha = read_csv(BASE_DIR / "isha_validation.csv")
    consensus = read_csv(BASE_DIR / "consensus_validation.csv")
    population = read_csv(POPULATION_PATH)

    agreement, reviewer_matrix, counts, disagreements = (
        reviewer_analysis(vidhi, isha)
    )

    # Verify that consensus preserves the original reviewer labels.
    original = vidhi[KEYS + ["manual_classification"]].merge(
        isha[KEYS + ["manual_classification"]],
        on=KEYS,
        suffixes=("_vidhi", "_isha"),
        validate="one_to_one"
    )

    check = consensus.merge(
        original,
        on=KEYS,
        validate="one_to_one"
    )

    if len(check) != 100:
        raise ValueError("Consensus sample mismatch.")

    if not check["vidhi_classification"].eq(
        check["manual_classification_vidhi"]
    ).all():
        raise ValueError("Consensus does not preserve Vidhi's reviews.")

    if not check["isha_classification"].eq(
        check["manual_classification_isha"]
    ).all():
        raise ValueError("Consensus does not preserve Isha's reviews.")

    df = reconstruct_labels(consensus, population)

    a = df["automated_classification"]
    c = df["consensus_classification"]

    automated_matrix = pd.crosstab(a, c).reindex(
        index=VALID_LABELS,
        columns=ALL_LABELS,
        fill_value=0
    )

    automated_matrix.index.name = "Automated"
    automated_matrix.columns.name = "Consensus"

    metrics = validation_metrics(df)
    classes = class_metrics(df)

    weights, weight_table = population_weights(df, population)
    weighted_metrics = validation_metrics(df, weights)

    df["population_weight"] = weights

    weighted_outcomes = (
        df.groupby("consensus_classification")["population_weight"]
        .sum()
        .reindex(ALL_LABELS, fill_value=0)
        .rename("weighted_count")
        .to_frame()
    )

    weighted_outcomes["percentage"] = (
        weighted_outcomes["weighted_count"] / weights.sum() * 100
    )

    errors = df.loc[c.ne("Unclear") & a.ne(c)].copy()

    errors["error_type"] = np.where(
        errors["consensus_classification"].eq("Ineligible"),
        "Eligibility error",
        "Classification error"
    )

    unresolved = df.loc[c.eq("Unclear")].copy()

    agreement.to_csv(
        RESULTS_DIR / "reviewer_agreement.csv", index=False
    )

    reviewer_matrix.to_csv(
        RESULTS_DIR / "reviewer_confusion_matrix.csv"
    )

    counts.to_csv(
        RESULTS_DIR / "reviewer_classification_counts.csv"
    )

    disagreements.to_csv(
        RESULTS_DIR / "reviewer_disagreements.csv", index=False
    )

    automated_matrix.to_csv(
        RESULTS_DIR / "automated_confusion_matrix.csv"
    )

    metrics.to_csv(
        RESULTS_DIR / "validation_metrics.csv", index=False
    )

    classes.to_csv(
        RESULTS_DIR / "class_metrics.csv", index=False
    )

    weighted_metrics.to_csv(
        RESULTS_DIR / "weighted_validation_metrics.csv", index=False
    )

    weight_table.to_csv(
        RESULTS_DIR / "population_weights.csv"
    )

    weighted_outcomes.to_csv(
        RESULTS_DIR / "weighted_outcomes.csv"
    )

    errors.to_csv(
        RESULTS_DIR / "validation_errors.csv", index=False
    )

    unresolved.to_csv(
        RESULTS_DIR / "unresolved_cases.csv", index=False
    )

    df.to_csv(
        RESULTS_DIR / "validation_comparison.csv", index=False
    )

    plot_matrix(
        reviewer_matrix,
        "Independent Reviewer Agreement (n=100)",
        "Isha's classification",
        "Vidhi's classification",
        FIGURES_DIR / "reviewer_agreement.png"
    )

    plot_matrix(
        automated_matrix,
        "Automated vs. Manual Consensus (n=100)",
        "Manual consensus",
        "Automated classification",
        FIGURES_DIR / "automated_validation.png"
    )

    plot_summary(
        df,
        FIGURES_DIR / "validation_summary.png"
    )

    print("\n===== REVIEWER AGREEMENT =====")
    print(agreement.to_string(index=False))

    print("\n===== AUTOMATED VS. CONSENSUS =====")
    print(automated_matrix)

    print("\n===== VALIDATION METRICS =====")
    print(metrics.to_string(index=False))

    print("\n===== CLASS METRICS =====")
    print(classes.to_string(index=False))

    print("\n===== POPULATION WEIGHTS =====")
    print(weight_table)

    print("\n===== WEIGHTED VALIDATION METRICS =====")
    print(weighted_metrics.to_string(index=False))

    print("\n===== WEIGHTED OUTCOMES =====")
    print(weighted_outcomes)

    print("\n===== ERRORS AND UNRESOLVED CASES =====")
    print("Errors:", len(errors))
    print("Unresolved:", len(unresolved))

    print(f"\nResults saved to: {RESULTS_DIR}")
    print(f"Figures saved to: {FIGURES_DIR}")


if __name__ == "__main__":
    main()
