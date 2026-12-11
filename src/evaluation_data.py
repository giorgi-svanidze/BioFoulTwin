"""Independent synthetic scenarios for detector evaluation.

All physical and biological parameters are illustrative.
These simulations are not experimental validation.
"""

import numpy as np
import pandas as pd

from src.biofilm_model import simulate_biofilm
from src.membrane_model import membrane_performance


SCENARIOS = [
    "healthy",
    "slow_biofouling",
    "rapid_biofouling",
    "sensor_spike",
    "sensor_drift",
    "temperature_variation"
]


def generate_evaluation_data(
    runs_per_scenario=100,
    days=180,
    seed=123
):

    rng = np.random.default_rng(seed)
    records = []
    time = np.arange(days)

    for scenario in SCENARIOS:

        for run in range(runs_per_scenario):

            biomass = np.zeros(days)

            J0 = rng.uniform(18, 24)
            dp0 = rng.uniform(0.3, 0.6)

            alpha = rng.uniform(0.3, 0.7)
            beta = rng.uniform(0.5, 1.5)

            onset = int(rng.integers(20, 51))

            # Biological fouling scenarios
            if scenario in [
                "slow_biofouling",
                "rapid_biofouling"
            ]:

                if scenario == "slow_biofouling":
                    mu = rng.uniform(0.09, 0.15)
                else:
                    mu = rng.uniform(0.20, 0.35)

                _, growth = simulate_biofilm(
                    days=days - onset - 1,
                    X0=0.001,
                    mu=mu,
                    X_max=1.0,
                    b=0.04
                )

                biomass[onset:] = growth

            performance = membrane_performance(
                biomass,
                J0=J0,
                channel_dp0=dp0,
                alpha=alpha,
                beta=beta
            )

            true_nf = performance[
                "normalized_flux"
            ].to_numpy()

            true_dp = (
                performance["channel_dp_bar"]
                .to_numpy() / dp0
            )

            # Temperature variation
            amplitude = (
                7 if scenario == "temperature_variation"
                else 2
            )

            temperature = (
                25
                + amplitude
                * np.sin(2 * np.pi * time / 90)
                + rng.normal(0, 0.3, days)
            )

            temp_factor = np.exp(
                0.025 * (temperature - 25)
            )

            raw_flux = (
                J0 * true_nf * temp_factor
                * (1 + rng.normal(0, 0.005, days))
            )

            nf = raw_flux / (J0 * temp_factor)

            dp = (
                true_dp
                + rng.normal(0, 0.005 / dp0, days)
            )

            # Temporary measurement disturbances
            if scenario == "sensor_spike":

                spike_days = rng.choice(
                    days, size=3, replace=False
                )

                nf[spike_days] -= rng.uniform(
                    0.03, 0.08, size=3
                )

            # Persistent sensor calibration error
            if scenario == "sensor_drift":

                drift = np.maximum(
                    time - onset, 0
                )

                nf -= drift * rng.uniform(
                    0.0003, 0.0008
                )

            # Defined ground truth:
            # at least 2% actual deterioration
            # in either physical performance signal.
            true_fouling = (
                (true_nf <= 0.98)
                | (true_dp >= 1.02)
            )

            unit_id = f"{scenario}-{run:03d}"

            df = pd.DataFrame({
                "unit_id": unit_id,
                "scenario": scenario,
                "day": time,
                "normalized_flux": nf,
                "relative_channel_dp": dp,
                "temperature_c": temperature,
                "true_biofilm_load": biomass,
                "true_normalized_flux": true_nf,
                "true_relative_channel_dp": true_dp,
                "true_fouling": true_fouling
            })

            records.append(df)

    return pd.concat(
        records, ignore_index=True
    )


if __name__ == "__main__":

    calibration = generate_evaluation_data(
        seed=123
    )

    testing = generate_evaluation_data(
        seed=456
    )

    calibration.to_csv(
        "data/calibration_scenarios.csv",
        index=False
    )

    testing.to_csv(
        "data/test_scenarios.csv",
        index=False
    )

    print("Evaluation datasets generated.")
    print(f"Calibration records: {len(calibration)}")
    print(f"Test records: {len(testing)}")

    print("\nIndependent test simulations:")
    print(
        testing.groupby("scenario")[
            "unit_id"
        ].nunique()
    )

