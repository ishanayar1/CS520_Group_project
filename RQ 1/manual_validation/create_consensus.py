from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent

KEYS = ["sample_id", "repo_name", "pr_number"]

LABELS = {
    "Spec + Code",
    "Spec Only",
    "Ineligible",
    "Unclear"
}

RESOLUTIONS = {
    "MV-007": (
        "Spec + Code",
        "Complete file-list review identified qualifying spec and code files."
    ),
    "MV-017": (
        "Spec Only",
        "Haskell .hs files are outside the protocol's code-extension list."
    ),
    "MV-025": (
        "Spec Only",
        "No qualifying code extensions under the existing protocol."
    ),
    "MV-046": (
        "Spec + Code",
        "Complete file-list review identified qualifying spec and code files."
    ),
    "MV-049": (
        "Spec Only",
        "Complete file-list review found no qualifying code files."
    ),
    "MV-055": (
        "Ineligible",
        "Claude command definition rather than a requirements specification."
    ),
    "MV-071": (
        "Spec Only",
        "Complete file-list review found no qualifying code files."
    ),
    "MV-079": (
        "Ineligible",
        "Claude slash-command prompt rather than a requirements specification."
    ),
    "MV-080": (
        "Ineligible",
        "Claude command definition rather than a requirements specification."
    ),
    "MV-085": (
        "Ineligible",
        "No qualifying requirements specification under the protocol."
    ),
    "MV-100": (
        "Spec Only",
        "Single changed specification file verified by Isha."
    )
}


def create_consensus(vidhi, isha):
    for reviewer in [vidhi, isha]:
        if len(reviewer) != 100:
            raise ValueError("Expected 100 reviews per reviewer.")

        if not reviewer["sample_id"].is_unique:
            raise ValueError("Duplicate sample IDs.")

        if not reviewer["manual_classification"].isin(LABELS).all():
            raise ValueError("Missing or invalid classification.")

    merged = vidhi.merge(
        isha,
        on=KEYS,
        suffixes=("_vidhi", "_isha"),
        validate="one_to_one"
    )

    if len(merged) != 100:
        raise ValueError("Reviewer samples do not match.")

    disagreements = set(
        merged.loc[
            merged["manual_classification_vidhi"]
            != merged["manual_classification_isha"],
            "sample_id"
        ]
    )

    if disagreements != set(RESOLUTIONS):
        raise ValueError(
            "Disagreements do not match recorded resolutions."
        )

    results = []

    for _, row in merged.iterrows():
        sample_id = row["sample_id"]
        v = row["manual_classification_vidhi"]
        i = row["manual_classification_isha"]

        if v == i:
            consensus = v

            if v == "Unclear":
                reason = "Neither reviewer could verify the changed-file list."
                status = "Unresolved"
            else:
                reason = "Both reviewers assigned the same classification."
                status = "Agreement"
        else:
            consensus, reason = RESOLUTIONS[sample_id]
            status = "Reconciled"

        results.append({
            "sample_id": sample_id,
            "repo_name": row["repo_name"],
            "pr_number": row["pr_number"],
            "pr_url": row["pr_url_vidhi"],
            "tools": row["tools_vidhi"],
            "vidhi_classification": v,
            "isha_classification": i,
            "consensus_classification": consensus,
            "resolution_status": status,
            "resolution_reason": reason
        })

    return pd.DataFrame(results).sort_values("sample_id")


def main():
    vidhi = pd.read_csv(
        BASE_DIR / "vidhi_validation.csv",
        dtype=str,
        keep_default_na=False
    )

    isha = pd.read_csv(
        BASE_DIR / "isha_validation.csv",
        dtype=str,
        keep_default_na=False
    )

    consensus = create_consensus(vidhi, isha)

    output = BASE_DIR / "consensus_validation.csv"
    consensus.to_csv(output, index=False)

    print("\n===== CONSENSUS CLASSIFICATIONS =====")
    print(consensus["consensus_classification"].value_counts())

    print("\n===== RESOLUTION STATUS =====")
    print(consensus["resolution_status"].value_counts())

    print("\n===== RECONCILED CASES =====")
    print(
        consensus.loc[
            consensus["resolution_status"].eq("Reconciled"),
            [
                "sample_id",
                "vidhi_classification",
                "isha_classification",
                "consensus_classification"
            ]
        ].to_string(index=False)
    )

    print(f"\nSaved: {output}")


if __name__ == "__main__":
    main()
