"""CIP cleaning and biofilm regrowth simulation.

Illustrative constant-pressure RO operating model.
Cleaning parameters require experimental validation.
"""

import numpy as np
import pandas as pd


def grow_biomass(x, mu, b, X_max):

    # Fourth-order Runge-Kutta integration
    # over one operating day.

    def rate(z):
        return mu * z * (1 - z / X_max) - b * z

    k1 = rate(x)
    k2 = rate(x + 0.5 * k1)
    k3 = rate(x + 0.5 * k2)
    k4 = rate(x + k3)

    return max(
        0,
        x + (k1 + 2*k2 + 2*k3 + k4) / 6
    )


def simulate_cleaning(
    policy="conventional",
    days=180,
    mu=0.25,
    b=0.05,
    X_max=1.0,
    X0=0.001,
    alpha=0.5,
    beta=1.0,
    J0=20.0,
    cleaning_efficiency=0.95,
    fixed_interval=30,
    proactive_threshold=0.95,
    downtime_hours=6,
    minimum_interval=7
):

    if policy not in (
        "fixed",
        "conventional",
        "proactive"
    ):
        raise ValueError("Unknown cleaning policy.")

    if not 0 <= cleaning_efficiency <= 1:
        raise ValueError("Invalid cleaning efficiency.")

    if not 0 <= downtime_hours <= 24:
        raise ValueError("Invalid downtime.")

    biomass = X0
    last_cleaning = 0

    records = []

    for day in range(days):

        pre_cip_biomass = biomass

        nf_before = 1 / (1 + alpha * biomass)
        dp_before = 1 + beta * biomass

        cip = False

        if day > 0:

            if policy == "fixed":

                cip = (
                    day - last_cleaning
                    >= fixed_interval
                )

            elif policy == "conventional":

                cip = (
                    nf_before <= 0.90
                    or dp_before >= 1.15
                )

            elif policy == "proactive":

                cip = (
                    nf_before <= proactive_threshold
                    or dp_before >= 1.15
                )

        # Minimum interval prevents unrealistically
        # frequent consecutive cleaning events.
        if day - last_cleaning < minimum_interval:
            cip = False

        if cip:

            biomass *= (
                1 - cleaning_efficiency
            )

            last_cleaning = day

        nf = 1 / (1 + alpha * biomass)
        dp = 1 + beta * biomass

        operating_hours = (
            24 - downtime_hours
            if cip else 24
        )

        flux = J0 * nf

        # Daily permeate production per membrane area.
        production = flux * operating_hours

        records.append({
            "day": day,
            "policy": policy,
            "pre_cip_biomass": pre_cip_biomass,
            "biofilm_load": biomass,
            "normalized_flux": nf,
            "relative_channel_dp": dp,
            "flux_lmh": flux,
            "cip_event": cip,
            "operating_hours": operating_hours,
            "production_L_m2": production
        })

        # Simplified growth during operating hours.
        next_biomass = grow_biomass(
            biomass, mu, b, X_max
        )

        biomass += (
            next_biomass - biomass
        ) * operating_hours / 24

    return pd.DataFrame(records)


if __name__ == "__main__":

    import matplotlib.pyplot as plt

    results = pd.concat([
        simulate_cleaning(policy="fixed"),
        simulate_cleaning(policy="conventional"),
        simulate_cleaning(policy="proactive")
    ], ignore_index=True)

    summary = results.groupby("policy").agg(
        cleaning_events=("cip_event", "sum"),
        average_flux=("normalized_flux", "mean"),
        production_L_m2=("production_L_m2", "sum"),
        operating_hours=("operating_hours", "sum")
    )

    summary["downtime_hours"] = (
        180 * 24 - summary["operating_hours"]
    )

    print("\nBIOFOULTWIN | CIP POLICY COMPARISON")
    print("=" * 60)
    print(summary.round(3).to_string())

    results.to_csv(
        "data/cip_simulation.csv",
        index=False
    )

    summary.to_csv(
        "data/cip_policy_summary.csv"
    )

    fig, axes = plt.subplots(
        3, 1,
        figsize=(12, 10),
        sharex=True
    )

    for policy, group in results.groupby("policy"):

        axes[0].plot(
            group["day"],
            group["biofilm_load"],
            label=policy
        )

        axes[1].plot(
            group["day"],
            group["normalized_flux"],
            label=policy
        )

        axes[2].plot(
            group["day"],
            group["production_L_m2"].cumsum(),
            label=policy
        )

    axes[1].axhline(
        0.90,
        color="red",
        linestyle="--",
        label="Conventional flux benchmark"
    )

    axes[0].set_ylabel("Relative biomass")
    axes[1].set_ylabel("Normalized flux")
    axes[2].set_ylabel("Cumulative production (L/m2)")
    axes[2].set_xlabel("Operating days")

    for ax in axes:
        ax.legend()
        ax.grid(alpha=0.2)

    fig.suptitle(
        "BioFoulTwin | CIP Cleaning Strategies"
    )

    plt.tight_layout()

    plt.savefig(
        "data/cip_policy_comparison.png",
        dpi=200
    )

    plt.close()

    print("\nCIP simulation and graph saved.")
