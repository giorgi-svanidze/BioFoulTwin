"""Economic analysis and CIP policy optimization.

All costs are adjustable illustrative assumptions.
This is a decision-support prototype, not a validated
industrial cleaning recommendation system.
"""

import numpy as np
import pandas as pd

from src.cip_model import simulate_cleaning


def calculate_cost(
    simulation,
    area_m2=1000,
    cip_cost=1500,
    water_value=1.50,
    J0=20
):

    days = len(simulation)

    ideal_volume = (
        J0 * 24 * days * area_m2 / 1000
    )

    actual_volume = (
        simulation["production_L_m2"].sum()
        * area_m2 / 1000
    )

    cleaning_events = int(
        simulation["cip_event"].sum()
    )

    cleaning_cost = (
        cleaning_events * cip_cost
    )

    lost_volume = (
        ideal_volume - actual_volume
    )

    production_loss = (
        lost_volume * water_value
    )

    total_cost = (
        cleaning_cost + production_loss
    )

    downtime = (
        days * 24
        - simulation["operating_hours"].sum()
    )

    # Evaluate deterioration before cleaning.
    biomass = simulation["pre_cip_biomass"]

    pre_flux = 1 / (1 + 0.5 * biomass)
    pre_pressure = 1 + biomass

    threshold_days = int(
        (
            (pre_flux <= 0.90)
            | (pre_pressure >= 1.15)
        ).sum()
    )

    return {
        "cleaning_events": cleaning_events,
        "downtime_hours": downtime,
        "ideal_production_m3": ideal_volume,
        "actual_production_m3": actual_volume,
        "lost_production_m3": lost_volume,
        "cleaning_cost_usd": cleaning_cost,
        "production_loss_usd": production_loss,
        "total_cost_usd": total_cost,
        "threshold_days": threshold_days
    }


def optimize_cleaning(
    area_m2=1000,
    cip_cost=1500,
    water_value=1.50,
    cleaning_efficiency=0.95,
    downtime_hours=6,
    days=180
):

    records = []

    scenarios = [
        ("conventional", 30, 0.90)
    ]

    # Fixed cleaning intervals: 7 to 60 days.
    for interval in range(7, 61):

        scenarios.append(
            ("fixed", interval, 0.90)
        )

    # Proactive flux thresholds: 90% to 99%.
    for threshold in np.linspace(
        0.90, 0.99, 46
    ):

        scenarios.append(
            ("proactive", 30, threshold)
        )

    for policy, interval, threshold in scenarios:

        simulation = simulate_cleaning(
            policy=policy,
            days=days,
            fixed_interval=interval,
            proactive_threshold=threshold,
            cleaning_efficiency=cleaning_efficiency,
            downtime_hours=downtime_hours
        )

        costs = calculate_cost(
            simulation,
            area_m2=area_m2,
            cip_cost=cip_cost,
            water_value=water_value
        )

        records.append({
            "policy": policy,
            "fixed_interval": (
                interval
                if policy == "fixed"
                else np.nan
            ),
            "proactive_threshold": (
                threshold
                if policy == "proactive"
                else np.nan
            ),
            **costs
        })

    results = pd.DataFrame(records)

    baseline = results.loc[
        results["policy"] == "conventional",
        "total_cost_usd"
    ].iloc[0]

    results["savings_vs_conventional"] = (
        baseline - results["total_cost_usd"]
    )

    return results.sort_values(
        "total_cost_usd"
    ).reset_index(drop=True)


if __name__ == "__main__":

    import matplotlib.pyplot as plt

    results = optimize_cleaning()

    results.to_csv(
        "data/cip_optimization_results.csv",
        index=False
    )

    conventional = results[
        results["policy"] == "conventional"
    ]

    # Economic optimum is not necessarily
    # acceptable under operational constraints.
    best = results.iloc[0]

    # Screen policies that do not reach
    # either conventional benchmark at daily checks.
    screened = results[
        results["threshold_days"] == 0
    ]

    print("\nBIOFOULTWIN | ECONOMIC OPTIMIZATION")
    print("=" * 60)

    print(f"Policies evaluated: {len(results)}")

    print("\nCONVENTIONAL BASELINE")
    print(conventional.T.round(3).to_string())

    print("\nLOWEST-COST TESTED POLICY")
    print(best.to_string())

    if not screened.empty:

        print("\nLOWEST-COST BENCHMARK-SCREENED POLICY")
        print(screened.iloc[0].to_string())

    else:
        print("\nNo policy passed the benchmark screen.")

    print("\nTOP FIVE ECONOMIC POLICIES")

    columns = [
        "policy",
        "fixed_interval",
        "proactive_threshold",
        "cleaning_events",
        "threshold_days",
        "total_cost_usd",
        "savings_vs_conventional"
    ]

    print(
        results[columns]
        .head(5)
        .round(3)
        .to_string(index=False)
    )

    fig, axes = plt.subplots(
        2, 1,
        figsize=(11, 9)
    )

    fixed = results[
        results["policy"] == "fixed"
    ].sort_values("fixed_interval")

    proactive = results[
        results["policy"] == "proactive"
    ].sort_values("proactive_threshold")

    axes[0].plot(
        fixed["fixed_interval"],
        fixed["total_cost_usd"],
        color="royalblue",
        label="Total economic loss"
    )

    axes[0].plot(
        fixed["fixed_interval"],
        fixed["cleaning_cost_usd"],
        "--",
        label="Cleaning cost"
    )

    axes[0].plot(
        fixed["fixed_interval"],
        fixed["production_loss_usd"],
        "--",
        label="Lost production value"
    )

    axes[0].set_xlabel(
        "Fixed cleaning interval (days)"
    )

    axes[1].plot(
        proactive["proactive_threshold"] * 100,
        proactive["total_cost_usd"],
        color="teal",
        label="Total economic loss"
    )

    axes[1].plot(
        proactive["proactive_threshold"] * 100,
        proactive["cleaning_cost_usd"],
        "--",
        label="Cleaning cost"
    )

    axes[1].plot(
        proactive["proactive_threshold"] * 100,
        proactive["production_loss_usd"],
        "--",
        label="Lost production value"
    )

    axes[1].set_xlabel(
        "Proactive normalized flux threshold (%)"
    )

    for ax in axes:

        ax.axhline(
            conventional["total_cost_usd"].iloc[0],
            color="red",
            linestyle=":",
            label="Conventional baseline"
        )

        ax.set_ylabel("Cost (USD)")
        ax.grid(alpha=0.2)
        ax.legend()

    fig.suptitle(
        "BioFoulTwin | CIP Economic Optimization"
    )

    plt.tight_layout()

    plt.savefig(
        "data/cip_optimization.png",
        dpi=200
    )

    plt.close()

    print("\nEconomic optimization completed.")

