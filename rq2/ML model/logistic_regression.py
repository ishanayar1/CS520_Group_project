from pathlib import Path, PurePosixPath

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, confusion_matrix, precision_recall_curve
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR.parent / "specmine-official/data/openspec_code_refs.parquet"
RESULTS_DIR = BASE_DIR / "results"
RANDOM_SEED = 42
DECISION_CUTOFF = 0.5
FULL_LOGISTIC = "Logistic regression (full)"
FULL_FOREST = "Random Forest (full)"


def load_references():
    references = pd.read_parquet(
        DATA_PATH, columns=["code_path", "task_done", "repo_name", "exists_at_anchor"]
    )
    outcomes = references["exists_at_anchor"]
    known_outcome = outcomes.isin([0, 1])
    known = references.loc[known_outcome].reset_index(drop=True)
    missing = known["exists_at_anchor"].eq(0).astype(int)

    print(
        f"Before filtering: {len(references):,} references across "
        f"{references['repo_name'].nunique():,} repositories "
        f"({outcomes.eq(1).sum():,} present, {missing.sum():,} missing, "
        f"{(~known_outcome).sum():,} unknown)."
    )
    print(
        f"After filtering: {len(known):,} references across "
        f"{known['repo_name'].nunique():,} repositories "
        f"({len(known) - missing.sum():,} present, {missing.sum():,} missing)."
    )
    return known, missing


def derive_features(references):
    features = references[["task_done"]].copy()
    written_paths = references["code_path"]
    # Parse the written paths without looking them up in a repository.
    paths = written_paths.map(lambda path: PurePosixPath(path.replace("\\", "/")))
    features["path_length"] = written_paths.str.len()
    features["folder_depth"] = paths.map(
        lambda path: len(path.parent.parts) - bool(path.anchor)
    )
    features["extension"] = paths.map(lambda path: path.suffix.lower() or "[none]")
    return features


def repository_folds(features, missing, repositories):
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    folds = list(splitter.split(features, missing, groups=repositories))
    for fold_number, (train, test) in enumerate(folds, start=1):
        train_repos = set(repositories.iloc[train])
        test_repos = set(repositories.iloc[test])
        if train_repos & test_repos:
            raise ValueError(f"Repository overlap in fold {fold_number}.")
        print(
            f"Fold {fold_number}: {len(train_repos)} train repos, {len(test_repos)} test repos, "
            f"0 overlapping repos, {missing.iloc[test].sum():,} missing of {len(test):,} test rows."
        )

    test_rows = pd.Index([row for _, test in folds for row in test])
    if not test_rows.sort_values().equals(missing.index):
        raise ValueError("Every eligible row must appear in exactly one test fold.")
    print(f"Verified one test-fold assignment for each of {len(test_rows):,} eligible rows.")
    return folds


def model_preprocessor(use_path_features):
    numeric_columns = ["task_done"]
    if use_path_features:
        numeric_columns.extend(["path_length", "folder_depth"])
    transformers = [("scale_numeric", StandardScaler(), numeric_columns)]
    if use_path_features:
        transformers.append(
            ("encode_extension", OneHotEncoder(handle_unknown="ignore"), ["extension"])
        )
    return ColumnTransformer(transformers)


def logistic_model(use_path_features):
    return make_pipeline(
        model_preprocessor(use_path_features),
        LogisticRegression(class_weight="balanced", solver="lbfgs", max_iter=1000),
    )


def summarize_run(name, missing, scores):
    flagged = scores >= DECISION_CUTOFF
    tn, fp, fn, tp = confusion_matrix(missing, flagged, labels=[0, 1]).ravel().tolist()
    flagged_count = tp + fp
    total_missing = tp + fn
    recall = tp / total_missing
    specificity = tn / (tn + fp)
    return {
        "run": name,
        "missing_precision": tp / flagged_count if flagged_count else float("nan"),
        "missing_recall": recall,
        "missing_f1": 2 * tp / (2 * tp + fp + fn),
        "average_precision": average_precision_score(missing, scores),
        "balanced_accuracy": (recall + specificity) / 2,
        "predicted_missing": flagged_count,
        "missing_caught": tp,
        "total_missing": total_missing,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "evaluation_rows": len(missing),
        "missing_prevalence": total_missing / len(missing),
    }


def save_precision_recall_plot(missing, scores_by_model, full_metrics):
    figure = Figure(figsize=(10, 6), layout="constrained")
    axes = figure.subplots()
    model_styles = {FULL_LOGISTIC: ("#1D5B9E", "--"), FULL_FOREST: ("#B54A16", "-")}
    for name, (color, linestyle) in model_styles.items():
        precision, recall, _ = precision_recall_curve(missing, scores_by_model[name])
        metrics = full_metrics.loc[name]
        axes.step(
            recall, precision, where="post", linewidth=2.4, color=color,
            linestyle=linestyle, label=f"{name} (AP {metrics['average_precision']:.3f})",
        )
        axes.scatter(
            metrics["missing_recall"], metrics["missing_precision"], s=90,
            color=color, edgecolor="white", linewidth=1.2, zorder=4,
        )

    missing_rate = missing.mean()
    axes.axhline(
        missing_rate, color="#575F69", linestyle=":", linewidth=2,
        label=f"Missing prevalence ({missing_rate:.2%})",
    )
    axes.set_title("Precision–recall on held-out repositories", fontsize=19, pad=12)
    axes.set_xlabel("Recall for missing references", fontsize=14)
    axes.set_ylabel("Precision for missing references", fontsize=14)
    axes.set(xlim=(0, 1), ylim=(0, 1.02))
    axes.set_axisbelow(True)
    axes.grid(color="#E2E6EB", linewidth=0.8)
    axes.tick_params(labelsize=12)
    axes.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    axes.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    cutoff_key = Line2D(
        [], [], color="#273341", marker="o", linestyle="none",
        label=f"Operating points at score ≥ {DECISION_CUTOFF:.2f}",
    )
    handles, _ = axes.get_legend_handles_labels()
    axes.legend(handles=[*handles, cutoff_key], loc="upper right", fontsize=11)
    figure.savefig(RESULTS_DIR / "precision_recall_comparison.png", dpi=300)


def save_confusion_matrices(full_metrics):
    figure = Figure(figsize=(11.5, 5), layout="constrained")
    panels = figure.subplots(1, 2)
    figure.suptitle(f"Missing-reference flags at score ≥ {DECISION_CUTOFF:.2f}", fontsize=19)
    class_labels = ["Present", "Missing"]
    maximum_count = full_metrics[["tn", "fp", "fn", "tp"]].max().max()
    for axes, (name, metrics) in zip(panels, full_metrics.iterrows()):
        counts = [[metrics["tn"], metrics["fp"]], [metrics["fn"], metrics["tp"]]]
        heatmap = axes.imshow(counts, cmap="Blues", vmin=0, vmax=maximum_count)
        axes.set_title(name, fontsize=15, pad=10)
        axes.set_xlabel("Predicted", fontsize=13)
        axes.set_ylabel("Actual", fontsize=13)
        axes.set_xticks([0, 1], class_labels, fontsize=12)
        axes.set_yticks([0, 1], class_labels, fontsize=12)
        axes.tick_params(length=0, pad=7)
        for actual, row in enumerate(counts):
            for predicted, count in enumerate(row):
                axes.text(
                    predicted, actual, f"{count:,}", ha="center", va="center",
                    fontsize=23, fontweight="bold",
                    color="white" if count > maximum_count * 0.6 else "#13243A",
                )

    colorbar = figure.colorbar(heatmap, ax=panels, shrink=0.85, pad=0.035)
    colorbar.set_label("Reference count", fontsize=12)
    colorbar.ax.tick_params(labelsize=11)
    figure.savefig(RESULTS_DIR / "confusion_matrices.png", dpi=300)


def main():
    references, missing = load_references()
    features = derive_features(references)
    repositories = references["repo_name"]
    folds = repository_folds(features, missing, repositories)

    runs = {
        "Always present": DummyClassifier(strategy="constant", constant=0),
        "Logistic regression (task status only)": logistic_model(use_path_features=False),
        FULL_LOGISTIC: logistic_model(use_path_features=True),
        FULL_FOREST: make_pipeline(
            model_preprocessor(use_path_features=True),
            RandomForestClassifier(
                n_estimators=200, min_samples_leaf=10, class_weight="balanced",
                random_state=RANDOM_SEED,
            ),
        ),
    }
    # cross_val_predict fits each pipeline on training rows and aligns held-out scores to row order.
    scores_by_model = {
        name: cross_val_predict(model, features, missing, cv=folds, method="predict_proba")[:, 1]
        for name, model in runs.items()
    }

    pooled_metrics = pd.DataFrame(
        [summarize_run(name, missing, scores) for name, scores in scores_by_model.items()]
    )
    pooled_metrics.insert(0, "evaluation", "Pooled out-of-fold")
    pooled_metrics.insert(1, "test_repositories", repositories.nunique())

    fold_rows = []
    for fold_number, (_, test) in enumerate(folds, start=1):
        for name, scores in scores_by_model.items():
            fold_rows.append({
                "fold": fold_number,
                "test_repositories": repositories.iloc[test].nunique(),
                **summarize_run(name, missing.iloc[test], scores[test]),
            })
    fold_metrics = pd.DataFrame(fold_rows)

    RESULTS_DIR.mkdir(exist_ok=True)
    pooled_metrics.to_csv(RESULTS_DIR / "model_comparison.csv", index=False, float_format="%.8f")
    fold_metrics.to_csv(RESULTS_DIR / "fold_metrics.csv", index=False, float_format="%.8f")
    full_metrics = pooled_metrics.set_index("run").loc[[FULL_LOGISTIC, FULL_FOREST]]
    save_precision_recall_plot(missing, scores_by_model, full_metrics)
    save_confusion_matrices(full_metrics)
    print("\nPooled out-of-fold metrics")
    print(pooled_metrics.to_string(index=False, na_rep="undefined"))
    print(f"\nOutputs saved in {RESULTS_DIR}")


if __name__ == "__main__":
    main()
