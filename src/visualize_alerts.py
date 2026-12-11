"""Visualize CUSUM alerts for an individual RO unit."""

import sys
import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("data/fleet_with_alerts.csv")
summary = pd.read_csv("data/alert_summary.csv")

unit = sys.argv[1] if len(sys.argv) > 1 else "RO-01"

group = df[df["unit_id"] == unit]
result = summary[summary["unit_id"] == unit]

if group.empty:
    raise ValueError(f"Unknown RO unit: {unit}")

early_day = result["cusum_alert_day"].iloc[0]
conventional_day = result[
    "conventional_alert_day"
].iloc[0]

fig, axes = plt.subplots(
    4, 1,
    figsize=(12, 12),
    sharex=True
)

axes[0].plot(
    group["day"],
    group["normalized_flux"],
    color="royalblue"
)

axes[0].axhline(
    0.90,
    color="red",
    linestyle="--",
    label="Conventional threshold"
)

axes[0].set_ylabel("Normalized flux")
axes[0].legend()

axes[1].plot(
    group["day"],
    group["relative_channel_dp"],
    color="darkorange"
)

axes[1].axhline(
    1.15,
    color="red",
    linestyle="--"
)

axes[1].set_ylabel("Relative channel DP")

axes[2].plot(
    group["day"],
    group["flux_cusum"],
    color="teal"
)

axes[2].axhline(
    0.10,
    color="red",
    linestyle="--"
)

axes[2].set_ylabel("Flux CUSUM")

axes[3].plot(
    group["day"],
    group["pressure_cusum"],
    color="purple"
)

axes[3].axhline(
    0.20,
    color="red",
    linestyle="--"
)

axes[3].set_ylabel("Pressure CUSUM")
axes[3].set_xlabel("Operating days")

for ax in axes:

    if pd.notna(early_day):
        ax.axvline(
            early_day,
            color="orange",
            linestyle="--",
            label="CUSUM alert"
        )

    if pd.notna(conventional_day):
        ax.axvline(
            conventional_day,
            color="red",
            linestyle=":",
            label="Conventional alert"
        )

    ax.grid(alpha=0.2)

axes[0].legend()

fig.suptitle(
    f"BioFoulTwin | {unit} Early-Warning Analysis"
)

plt.tight_layout()

output = f"data/{unit}_early_warning.png"

plt.savefig(output, dpi=200)
plt.close()

print(f"Graph saved to {output}")
