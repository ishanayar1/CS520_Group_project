"""Visualizations for the RQ1 file-level analysis."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def create_visualizations(
    analysis: pd.DataFrame, results_dir: Path = RESULTS_DIR
) -> None:
    """Write the code-file histogram and specification/code scatter plot."""
    required = {"spec_files", "code_files"}
    missing = sorted(required - set(analysis.columns))
    if missing:
        raise ValueError(f"Analysis is missing columns: {missing}")
    figures_dir = results_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    fig, axis = plt.subplots(figsize=(8, 5))
    axis.hist(analysis["code_files"], bins=30, edgecolor="black")
    axis.set_xlabel("Number of code files")
    axis.set_ylabel("Number of PRs")
    axis.set_title("Code-file distribution in specification-changing PRs")
    fig.tight_layout()
    fig.savefig(figures_dir / "file_distribution.png", dpi=200)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(8, 5))
    axis.scatter(analysis["spec_files"], analysis["code_files"], alpha=0.4)
    axis.set_xlabel("Number of specification files")
    axis.set_ylabel("Number of code files")
    axis.set_title("Specification-file count vs. code-file count")
    fig.tight_layout()
    fig.savefig(figures_dir / "spec_vs_code.png", dpi=200)
    plt.close(fig)
