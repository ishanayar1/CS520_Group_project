import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

refs = pd.read_parquet("../../specmine-official/data/openspec_code_refs.parquet")
trees = pd.read_parquet("../../specmine-official/data/repo_trees.parquet")

known = refs[refs["exists_at_anchor"].isin([0, 1])].copy()

truncated_repos = set(
    trees.loc[trees["truncated"] == 1, "repo_name"]
)

filtered = known[
    ~known["repo_name"].isin(truncated_repos)
]

original = known.groupby("task_done")["exists_at_anchor"].mean() * 100
excluded = filtered.groupby("task_done")["exists_at_anchor"].mean() * 100

x = np.arange(2)
width = 0.34

fig, ax = plt.subplots(figsize=(7.5, 4.5))

bars1 = ax.bar(
    x - width / 2,
    [original[0], original[1]],
    width,
    label="Original",
    color="#2878B5"
)

bars2 = ax.bar(
    x + width / 2,
    [excluded[0], excluded[1]],
    width,
    label="Excluding truncated repo",
    color="#E69F00"
)

ax.set_xticks(x)
ax.set_xticklabels(["Incomplete", "Completed"])
ax.set_ylabel("Existing code paths (%)")
ax.set_ylim(0, 110)
ax.set_title("RQ2 Robustness Check")
ax.legend()

for bars in [bars1, bars2]:
    for bar in bars:
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1,
            f"{bar.get_height():.2f}%",
            ha="center",
            fontsize=10
        )

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

plt.tight_layout()

Path("results").mkdir(exist_ok=True)
plt.savefig("results/rq2_robustness.png", dpi=300)
plt.close()

print("Saved: results/rq2_robustness.png")