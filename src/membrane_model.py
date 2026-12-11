"""RO membrane performance model.

Illustrative resistance-based model.
Parameters require experimental calibration.
"""

import numpy as np
import pandas as pd

from src.biofilm_model import simulate_biofilm


def membrane_performance(
    biomass,
    J0=20.0,
    TMP0=12.0,
    osmotic_pressure=2.0,
    channel_dp0=0.5,
    alpha=0.5,
    beta=1.0
):
    """Calculate membrane performance from biofilm load."""

    biomass = np.asarray(biomass)

    # Relative fouling resistance
    resistance_ratio = alpha * biomass

    # Scenario A: constant-pressure operation
    flux = J0 / (1 + resistance_ratio)

    # Flux relative to clean membrane conditions
    normalized_flux = flux / J0

    # Scenario B: constant-flux operation
    required_tmp = (
        osmotic_pressure
        + (TMP0 - osmotic_pressure)
        * (1 + resistance_ratio)
    )

    # Empirical feed-channel pressure drop
    channel_dp = channel_dp0 * (1 + beta * biomass)

    return pd.DataFrame({
        "biofilm_load": biomass,
        "resistance_ratio": resistance_ratio,
        "flux_lmh": flux,
        "normalized_flux": normalized_flux,
        "required_tmp_bar": required_tmp,
        "channel_dp_bar": channel_dp
    })


if __name__ == "__main__":
    import matplotlib.pyplot as plt

    time, biomass = simulate_biofilm()

    df = membrane_performance(biomass)
    df.insert(0, "day", time)

    df.to_csv(
        "data/membrane_performance.csv",
        index=False
    )

    fig, axes = plt.subplots(
        4, 1,
        figsize=(10, 12),
        sharex=True
    )

    plots = [
        ("biofilm_load", "Relative biomass", "teal"),
        ("flux_lmh", "Flux (LMH)", "royalblue"),
        ("required_tmp_bar", "Required TMP (bar)", "darkorange"),
        ("channel_dp_bar", "Channel pressure drop (bar)", "firebrick")
    ]

    for ax, (column, label, color) in zip(axes, plots):
        ax.plot(
            df["day"],
            df[column],
            color=color,
            linewidth=2
        )
        ax.set_ylabel(label)
        ax.grid(alpha=0.25)

    axes[-1].set_xlabel("Operating time (days)")

    fig.suptitle(
        "BioFoulTwin | RO Membrane Performance"
    )

    plt.tight_layout()

    plt.savefig(
        "data/membrane_performance.png",
        dpi=200
    )

    plt.close()

    print("Membrane simulation completed successfully.")
    print(df.iloc[[0, 30, 60, 180]].to_string(index=False))
    print("CSV and graph saved in data/.")

