from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR.parent / "results_full" / "classified_prs.csv"

SEED = 42
SAMPLE_PER_CLASS = 50
PR_KEYS = ["repo_name", "pr_number"]


def generate_sample():
    prs = pd.read_csv(INPUT_FILE)

    if prs.duplicated(PR_KEYS).any():
        raise ValueError("Duplicate PRs found.")

    required = PR_KEYS + ["tools", "classification"]

    if prs[required].isna().any().any():
        raise ValueError("Missing required values.")

    if not prs["classification"].isin(
        ["Spec + Code", "Spec Only"]
    ).all():
        raise ValueError("Unexpected classification.")

    prs = prs.sort_values(PR_KEYS).reset_index(drop=True)

    samples = []

    for label in ["Spec + Code", "Spec Only"]:
        group = prs[prs["classification"] == label]

        sample = group.sample(
            n=SAMPLE_PER_CLASS,
            random_state=SEED
        )

        samples.append(sample)

    sample = pd.concat(samples, ignore_index=True)

    sample = sample.sample(
        frac=1,
        random_state=SEED
    ).reset_index(drop=True)

    sample.insert(
        0,
        "sample_id",
        [f"MV-{i:03d}" for i in range(1, len(sample) + 1)]
    )

    sample["pr_url"] = (
        "https://github.com/"
        + sample["repo_name"]
        + "/pull/"
        + sample["pr_number"].astype(str)
        + "/files"
    )

    answer_key = sample[
        [
            "sample_id",
            "repo_name",
            "pr_number",
            "classification"
        ]
    ].copy()

    answer_key = answer_key.rename(
        columns={"classification": "automated_classification"}
    )

    review = sample[
        [
            "sample_id",
            "repo_name",
            "pr_number",
            "pr_url",
            "tools"
        ]
    ].copy()

    review_columns = [
        "accessible",
        "spec_present",
        "code_outside_specdir",
        "manual_classification",
        "spec_file_evidence",
        "code_file_evidence",
        "review_date",
        "notes"
    ]

    for column in review_columns:
        review[column] = ""

    outputs = {
        "validation_sample.csv": review,
        "vidhi_validation.csv": review,
        "isha_validation.csv": review,
        "automated_labels.csv": answer_key
    }

    for filename in outputs:
        if (BASE_DIR / filename).exists():
            raise FileExistsError(
                f"{filename} already exists. "
                "Stopping to avoid overwriting review data."
            )

    for filename, data in outputs.items():
        data.to_csv(BASE_DIR / filename, index=False)

    print("===== MANUAL VALIDATION SAMPLE =====")
    print(f"Population: {len(prs)}")
    print(f"Sample size: {len(sample)}")
    print(f"Random seed: {SEED}")
    print(f"PRs per classification: {SAMPLE_PER_CLASS}")
    print(f"Unique repositories: {sample['repo_name'].nunique()}")
    print(f"Duplicate PRs: {sample.duplicated(PR_KEYS).sum()}")

    print("\n===== TOOL DISTRIBUTION =====")
    print(sample["tools"].value_counts().to_string())

    print("\n===== GENERATED FILES =====")
    for filename in outputs:
        print(filename)


if __name__ == "__main__":
    generate_sample()
