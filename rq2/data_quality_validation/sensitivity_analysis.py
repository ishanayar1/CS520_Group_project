import pandas as pd
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from pathlib import Path

# ==========================================
# 1. Load dataset
# ==========================================

df = pd.read_parquet("../../specmine-official/data/openspec_code_refs.parquet")

# Keep only completed and incomplete tasks
df = df[df["task_done"].isin([0, 1])].copy()

# Check that non-missing existence values are binary
valid_values = df["exists_at_anchor"].dropna()

if not valid_values.isin([0, 1]).all():
    raise ValueError(
        "Unexpected exists_at_anchor values found. "
        "Please check the dataset."
    )

# ==========================================
# 2. Define sensitivity scenarios
# ==========================================

scenarios = {
    "Exclude Missing": df.dropna(
        subset=["exists_at_anchor"]
    ).copy(),

    "Missing as Absent": df.assign(
        exists_at_anchor=df["exists_at_anchor"].fillna(0)
    ),

    "Missing as Present": df.assign(
        exists_at_anchor=df["exists_at_anchor"].fillna(1)
    )
}

# ==========================================
# 3. Calculate existence rates
# ==========================================

results = []

for scenario_name, scenario_df in scenarios.items():

    for task_done, group in scenario_df.groupby("task_done"):

        total = len(group)

        existing = int(
            (group["exists_at_anchor"] == 1).sum()
        )

        rate = existing / total * 100

        results.append({
            "scenario": scenario_name,
            "task_done": task_done,
            "task_status": (
                "Completed" if task_done == 1
                else "Incomplete"
            ),
            "total_references": total,
            "existing_references": existing,
            "existence_rate": rate
        })

results_df = pd.DataFrame(results)

# ==========================================
# 4. Print results
# ==========================================

print("\n=== RQ2 Sensitivity Analysis ===")

print(
    results_df[
        [
            "scenario",
            "task_status",
            "total_references",
            "existing_references",
            "existence_rate"
        ]
    ].to_string(index=False)
)

# ==========================================
# 5. Save results to CSV
# ==========================================

Path("results").mkdir(exist_ok=True)

results_df.to_csv(
    "results/rq2_sensitivity.csv",
    index=False
)

# ==========================================
# 6. Create visualization
# ==========================================

scenario_order = [
    "Exclude Missing",
    "Missing as Absent",
    "Missing as Present"
]

incomplete_rates = []
completed_rates = []

for scenario in scenario_order:

    subset = results_df[
        results_df["scenario"] == scenario
    ]

    incomplete_rates.append(
        subset.loc[
            subset["task_status"] == "Incomplete",
            "existence_rate"
        ].iloc[0]
    )

    completed_rates.append(
        subset.loc[
            subset["task_status"] == "Completed",
            "existence_rate"
        ].iloc[0]
    )

x = list(range(len(scenario_order)))
width = 0.35

fig, ax = plt.subplots(figsize=(9, 5.5))

bars1 = ax.bar(
    [i - width / 2 for i in x],
    incomplete_rates,
    width,
    label="Incomplete",
    color="#E69F00"
)

bars2 = ax.bar(
    [i + width / 2 for i in x],
    completed_rates,
    width,
    label="Completed",
    color="#0072B2"
)

# Add percentage labels
for bars in [bars1, bars2]:
    for bar in bars:
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1,
            f"{bar.get_height():.1f}%",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold"
        )

ax.set_title(
    "Sensitivity of Code-Path Existence Rates\n"
    "to Missing-Value Assumptions",
    fontsize=14,
    pad=15
)

ax.set_ylabel(
    "Code-Path Existence Rate (%)",
    fontsize=11
)

ax.set_xticks(x)
ax.set_xticklabels(scenario_order)

ax.set_ylim(0, 105)

ax.legend(frameon=False)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

ax.yaxis.grid(
    True,
    linestyle="--",
    alpha=0.25
)

ax.set_axisbelow(True)

plt.tight_layout()

# ==========================================
# 7. Save chart
# ==========================================

plt.savefig(
    "results/rq2_sensitivity.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

print("\nResults saved:")
print("results/rq2_sensitivity.csv")
print("results/rq2_sensitivity.png")