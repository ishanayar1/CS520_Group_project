import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

df = pd.read_parquet("../../specmine-official/data/openspec_code_refs.parquet")

rates = (
    df.groupby("task_done")["exists_at_anchor"]
    .apply(lambda x: x.isna().mean() * 100)
    .reindex([0, 1])
)

fig, ax = plt.subplots(figsize=(7, 4.5))

bars = ax.bar(
    ["Incomplete", "Completed"],
    rates.values,
    color=["#E69F00", "#2878B5"],
    width=0.55
)

ax.set_title("Unknown Code-Path Existence by Task Status")
ax.set_ylabel("Unknown existence labels (%)")
ax.set_ylim(0, 14)

for bar, rate in zip(bars, rates.values):
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 0.3,
        f"{rate:.2f}%",
        ha="center",
        fontsize=11
    )

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

plt.tight_layout()

Path("results").mkdir(exist_ok=True)
plt.savefig("results/rq2_missing_values.png", dpi=300)
plt.close()

print("Saved: results/rq2_missing_values.png")