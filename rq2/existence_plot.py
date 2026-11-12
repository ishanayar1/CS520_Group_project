
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"
FIGURES_DIR = RESULTS_DIR / "figures"

FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# Load summary statistics
df = pd.read_csv(RESULTS_DIR / "summary_statistics.csv")

# Convert task status to readable labels
df["task_status"] = df["task_done"].map({
    0: "Incomplete",
    1: "Completed"
})

# Plot existence rates
plt.figure(figsize=(7, 5))

bars = plt.bar(
    df["task_status"],
    df["existence_rate_pct"]
)

plt.ylabel("Existing code paths (%)")
plt.xlabel("Task completion status")
plt.title("Code Path Existence by OpenSpec Task Status")
plt.ylim(0, 100)

# Add percentage labels above bars
for bar in bars:
    height = bar.get_height()
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height + 1,
        f"{height:.2f}%",
        ha="center"
    )

plt.tight_layout()

# Save the figure
output_path = FIGURES_DIR / "existence_rates.png"
plt.savefig(output_path, dpi=300)
plt.close()

print("Chart saved to:", output_path)
