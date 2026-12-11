"""Visualize synthetic RO fleet performance."""

import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("data/synthetic_ro_fleet.csv")

fig, axes = plt.subplots(
    2, 1,
    figsize=(12, 9),
    sharex=True
)

for unit, group in df.groupby("unit_id"):

    axes[0].plot(
        group["day"],
        group["normalized_flux"],
        alpha=0.75,
        label=unit
    )

    axes[1].plot(
        group["day"],
        group["relative_channel_dp"],
        alpha=0.75
    )

axes[0].axhline(
    0.90,
    color="red",
    linestyle="--",
    label="10% flux decline"
)

axes[1].axhline(
    1.15,
    color="red",
    linestyle="--",
    label="15% pressure drop increase"
)

axes[0].set_ylabel("Normalized permeate flux")
axes[1].set_ylabel("Relative channel pressure drop")
axes[1].set_xlabel("Operating time (days)")

axes[0].legend(
    fontsize=7,
    ncol=4
)

axes[1].legend()

for ax in axes:
    ax.grid(alpha=0.2)

fig.suptitle(
    "BioFoulTwin | Synthetic RO Fleet Performance"
)

plt.tight_layout()
plt.savefig("data/fleet_performance.png", dpi=200)
plt.close()

print("Fleet visualization saved successfully.")
