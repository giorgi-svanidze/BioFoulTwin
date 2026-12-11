"""Visualize early-warning performance."""

import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("data/fleet_alerts.csv")
summary = pd.read_csv("data/alert_summary.csv")

unit = "RO-01"

group = df[df["unit_id"] == unit]
result = summary[summary["unit_id"] == unit].iloc[0]

fig, axes = plt.subplots(
    3, 1, figsize=(12, 10), sharex=True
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

axes[1].plot(
    group["day"],
    group["relative_channel_dp"],
    color="darkorange"
)

axes[1].axhline(
    1.15,
    color="red",
    linestyle="--",
    label="Conventional threshold"
)

axes[1].set_ylabel("Relative channel pressure drop")

axes[2].plot(
    group["day"],
    group["flux_cusum"],
    label="Flux CUSUM"
)

axes[2].plot(
    group["day"],
    group["dp_cusum"],
    label="Pressure drop CUSUM"
)

axes[2].axhline(
    8.0,
    color="red",
    linestyle="--",
    label="CUSUM control limit"
)

axes[2].set_yscale("symlog")
axes[2].set_ylabel("CUSUM score")

for ax in axes:

    if pd.notna(result["early_warning_day"]):
        ax.axvline(
            result["early_warning_day"],
            color="green",
            linestyle="--",
            label="Early warning"
        )

    if pd.notna(result["conventional_alert_day"]):
        ax.axvline(
            result["conventional_alert_day"],
            color="red",
            linestyle=":",
            label="Conventional alert"
        )

    ax.grid(alpha=0.2)
    ax.legend(fontsize=8)

axes[-1].set_xlabel("Operating time (days)")

fig.suptitle(
    f"BioFoulTwin | Early Warning Analysis | {unit}"
)

plt.tight_layout()

plt.savefig(
    "data/early_warning_analysis.png",
    dpi=200
)

plt.close()

print("Early-warning visualization saved.")
