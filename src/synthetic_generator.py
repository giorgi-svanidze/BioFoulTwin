"""Generate synthetic RO operating data.

All parameters are illustrative and require calibration.
The fleet operates at approximately constant TMP.
"""

import numpy as np
import pandas as pd

from src.biofilm_model import simulate_biofilm
from src.membrane_model import membrane_performance


def generate_fleet(n_units=20, days=180, seed=42):

    rng = np.random.default_rng(seed)
    fleet = []

    for unit in range(1, n_units + 1):

        # Unit-specific biological parameters
        mu = rng.uniform(0.06, 0.30)
        b = rng.uniform(0.03, 0.06)
        X0 = rng.uniform(0.0001, 0.002)
        X_max = rng.uniform(0.6, 1.0)

        # Unit-specific membrane parameters
        J0 = rng.uniform(18, 24)
        TMP0 = rng.uniform(11, 15)
        channel_dp0 = rng.uniform(0.3, 0.6)

        alpha = rng.uniform(0.3, 0.7)
        beta = rng.uniform(0.5, 1.5)

        # Simulate underlying biofilm growth
        time, biomass = simulate_biofilm(
            days=days - 1,
            X0=X0,
            mu=mu,
            X_max=X_max,
            b=b
        )

        # Calculate membrane performance
        performance = membrane_performance(
            biomass,
            J0=J0,
            TMP0=TMP0,
            channel_dp0=channel_dp0,
            alpha=alpha,
            beta=beta
        )

        # Simulate temperature and conductivity
        temperature = (
            25
            + 2 * np.sin(2 * np.pi * time / 90)
            + rng.normal(0, 0.3, days)
        )

        conductivity = (
            rng.uniform(500, 1000)
            + rng.normal(0, 15, days)
        )

        # Approximately constant-pressure operation
        tmp = TMP0 + rng.normal(0, 0.03, days)

        # Illustrative temperature sensitivity
        temp_factor = np.exp(
            0.025 * (temperature - 25)
        )

        # Add measurement noise to permeate flux
        flux = (
            performance["flux_lmh"].to_numpy()
            * temp_factor
            * (1 + rng.normal(0, 0.005, days))
        )

        # Correct flux to reference temperature
        normalized_flux = flux / (J0 * temp_factor)

        # Feed-channel pressure drop measurement
        channel_dp = (
            performance["channel_dp_bar"].to_numpy()
            + rng.normal(0, 0.005, days)
        )

        # Assemble operating records
        df = pd.DataFrame({
            "unit_id": f"RO-{unit:02d}",
            "day": time.astype(int),
            "flux_lmh": flux,
            "normalized_flux": normalized_flux,
            "tmp_bar": tmp,
            "channel_dp_bar": channel_dp,
            "relative_channel_dp": channel_dp / channel_dp0,
            "temperature_c": temperature,
            "feed_conductivity_us_cm": conductivity,
            "true_biofilm_load": biomass,
            "baseline_flux_lmh": J0,
            "baseline_channel_dp_bar": channel_dp0,
            "growth_rate": mu,
            "decay_rate": b
        })

        fleet.append(df)

    return pd.concat(fleet, ignore_index=True)


if __name__ == "__main__":

    df = generate_fleet()

    df.to_csv(
        "data/synthetic_ro_fleet.csv",
        index=False
    )

    print("Synthetic RO fleet generated successfully.")
    print(f"Total RO units: {df['unit_id'].nunique()}")
    print(f"Total records: {len(df)}")
    print(f"Days per unit: {df['day'].nunique()}")

    print("\nFirst five records:")
    print(df.head().to_string(index=False))

    print("\nDataset saved to:")
    print("data/synthetic_ro_fleet.csv")
