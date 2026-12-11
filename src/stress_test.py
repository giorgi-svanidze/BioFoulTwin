"""Advanced synthetic stress testing for BioFoulTwin.

Scenario parameters are illustrative, not experimentally
calibrated. This module tests diagnostic robustness.
"""

import numpy as np
import pandas as pd

from src.diagnostics import diagnose, evaluate_diagnostics


SCENARIOS = [
    "healthy",
    "biofouling",
    "mineral_scaling",
    "channel_blockage",
    "flux_sensor_drift",
    "pressure_sensor_drift",
    "correlated_sensor_drift",
    "mixed_fouling",
    "imperfect_normalization"
]


def generate_stress_data(
    runs_per_scenario=100,
    days=180,
    seed=2027
):

    rng = np.random.default_rng(seed)
    records = []
    time = np.arange(days)

    for scenario in SCENARIOS:

        for run in range(runs_per_scenario):

            onset = rng.integers(20, 61)
            elapsed = np.maximum(time - onset, 0)

            biomass = np.zeros(days)
            scaling = np.zeros(days)
            blockage = np.zeros(days)

            flux_drift = np.zeros(days)
            pressure_drift = np.zeros(days)

            # Biological fouling
            if scenario in [
                "biofouling",
                "mixed_fouling"
            ]:

                rate = rng.uniform(0.04, 0.25)
                capacity = rng.uniform(0.5, 0.95)

                biomass = capacity / (
                    1 + 500 * np.exp(-rate * elapsed)
                )

                biomass[time < onset] = 0

            # Mineral scaling
            if scenario in [
                "mineral_scaling",
                "mixed_fouling"
            ]:

                scaling = (
                    rng.uniform(0.2, 0.7)
                    * (1 - np.exp(
                        -rng.uniform(0.008, 0.035)
                        * elapsed
                    ))
                )

            # Feed-channel blockage
            if scenario == "channel_blockage":

                blockage = (
                    rng.uniform(0.2, 0.7)
                    * (1 - np.exp(-0.04 * elapsed))
                )

            # Instrumentation faults
            if scenario in [
                "flux_sensor_drift",
                "correlated_sensor_drift"
            ]:

                flux_drift = (
                    elapsed
                    * rng.uniform(0.0003, 0.0008)
                )

            if scenario in [
                "pressure_sensor_drift",
                "correlated_sensor_drift"
            ]:

                pressure_drift = (
                    elapsed
                    * rng.uniform(0.0005, 0.0015)
                )

            # Variable physical coupling
            alpha = rng.uniform(0.15, 0.8)
            beta = rng.uniform(0.15, 1.5)

            scale_pressure = rng.uniform(0.05, 0.6)

            # Underlying physical performance
            true_nf = 1 / (
                1
                + alpha * biomass
                + scaling
                + 0.05 * blockage
            )

            true_dp = (
                1
                + beta * biomass
                + scale_pressure * scaling
                + blockage
            )

            # Temperature and measurement noise
            temperature = (
                25
                + 5 * np.sin(2 * np.pi * time / 90)
                + rng.normal(0, 0.3, days)
            )

            nf = (
                true_nf
                - flux_drift
                + rng.normal(0, 0.007, days)
            )

            dp = (
                true_dp
                + pressure_drift
                + rng.normal(0, 0.015, days)
            )

            # Imperfect temperature compensation
            if scenario == "imperfect_normalization":

                mismatch = rng.uniform(-0.008, 0.008)

                nf *= np.exp(
                    mismatch * (temperature - 25)
                )

            # Biofouling-specific contribution
            biofilm_nf = 1 / (
                1 + alpha * biomass
            )

            biofilm_dp = 1 + beta * biomass

            true_fouling = (
                (biofilm_nf <= 0.98)
                | (biofilm_dp >= 1.02)
            )

            records.append(pd.DataFrame({
                "unit_id": f"{scenario}-{run:03d}",
                "scenario": scenario,
                "day": time,
                "normalized_flux": nf,
                "relative_channel_dp": dp,
                "temperature_c": temperature,
                "true_biofilm_load": biomass,
                "true_scaling_load": scaling,
                "true_blockage_load": blockage,
                "true_fouling": true_fouling
            }))

    return pd.concat(records, ignore_index=True)


if __name__ == "__main__":

    df = generate_stress_data()

    diagnosed = diagnose(df)
    summary = evaluate_diagnostics(diagnosed)

    actual = summary["actual_fouling"]
    predicted = summary["suspected_biofouling"]

    tp = int((actual & predicted).sum())
    fp = int((~actual & predicted).sum())
    tn = int((~actual & ~predicted).sum())
    fn = int((actual & ~predicted).sum())

    precision = tp / (tp + fp) if tp + fp else np.nan
    recall = tp / (tp + fn) if tp + fn else np.nan
    fpr = fp / (fp + tn) if fp + tn else np.nan

    comparable = summary.loc[
        actual & predicted,
        "lead_time_days"
    ].dropna()

    print("\nBIOFOULTWIN | ADVANCED STRESS TEST")
    print("=" * 55)

    print(f"Simulations: {len(summary)}")
    print(f"Sensor records: {len(df)}")

    print(f"\nTrue positives:  {tp}")
    print(f"False positives: {fp}")
    print(f"True negatives:  {tn}")
    print(f"False negatives: {fn}")

    print(f"\nPrecision: {precision:.2%}")
    print(f"Recall: {recall:.2%}")
    print(f"False-positive rate: {fpr:.2%}")

    print(
        "Median lead time: "
        f"{comparable.median():.2f} days"
    )

    print("\nALARM RATES BY SCENARIO")
    print("=" * 55)

    rates = summary.groupby("scenario")[
        [
            "actual_fouling",
            "generic_alert",
            "suspected_biofouling"
        ]
    ].mean()

    print(rates.round(3).to_string())

    summary.to_csv(
        "data/stress_test_results.csv",
        index=False
    )

    rates.to_csv(
        "data/stress_test_scenario_summary.csv"
    )

    print("\nStress testing completed.")

