"""Adaptive mechanistic forecasting for BioFoulTwin.

Fits a dimensionless fouling-resistance state to
historical flux and pressure measurements.

Parameters are effective model coefficients, not
independently identified biological constants.
"""

import numpy as np
import pandas as pd

from scipy.optimize import least_squares


def fouling_state(t, r0, rate, capacity):

    return capacity / (
        1
        + (capacity / r0 - 1)
        * np.exp(-rate * t)
    )


def predict_signals(t, parameters):

    r0, rate, capacity, gamma = parameters

    resistance = fouling_state(
        t, r0, rate, capacity
    )

    nf = 1 / (1 + resistance)

    dp = 1 + gamma * resistance

    return nf, dp, resistance


def fit_model(history):

    history = history.sort_values("day")

    t = history["day"].to_numpy()
    t = t - t[0]

    nf = history["normalized_flux"].to_numpy()
    dp = history["relative_channel_dp"].to_numpy()

    def residuals(parameters):

        pred_nf, pred_dp, _ = predict_signals(
            t, parameters
        )

        # Illustrative measurement-noise scales.
        flux_residual = (
            pred_nf - nf
        ) / 0.005

        pressure_residual = (
            pred_dp - dp
        ) / 0.015

        return np.concatenate([
            flux_residual,
            pressure_residual
        ])

    lower = [0.000001, 0.001, 0.02, 0.1]
    upper = [0.019, 0.40, 1.5, 10.0]

    candidates = []

    for initial_rate in [0.04, 0.12, 0.25]:

        fit = least_squares(
            residuals,
            x0=[
                0.001,
                initial_rate,
                0.4,
                2.0
            ],
            bounds=(lower, upper),
            loss="soft_l1",
            max_nfev=500
        )

        if fit.success:
            candidates.append(fit)

    if not candidates:
        raise RuntimeError(
            "Adaptive parameter fitting failed."
        )

    best = min(
        candidates,
        key=lambda result: result.cost
    )

    return best.x


def adaptive_forecast(
    df,
    current_day,
    horizon=30
):

    history = df.loc[
        df["day"] <= current_day
    ].sort_values("day").copy()

    if len(history) < 7:
        raise ValueError(
            "At least seven observations required."
        )

    parameters = fit_model(history)

    days = np.arange(
        current_day,
        current_day + horizon + 1
    )

    elapsed = (
        days - history["day"].iloc[0]
    )

    nf, dp, resistance = predict_signals(
        elapsed,
        parameters
    )

    forecast = pd.DataFrame({
        "day": days,
        "normalized_flux": nf,
        "relative_channel_dp": dp,
        "estimated_resistance_ratio": resistance
    })

    crossing = forecast.loc[
        (forecast["normalized_flux"] <= 0.90)
        | (forecast["relative_channel_dp"] >= 1.15),
        "day"
    ]

    predicted_day = (
        crossing.min()
        if not crossing.empty else np.nan
    )

    info = {
        "current_day": current_day,
        "initial_resistance": parameters[0],
        "effective_growth_rate": parameters[1],
        "resistance_capacity": parameters[2],
        "pressure_sensitivity": parameters[3],
        "predicted_threshold_day": predicted_day,
        "predicted_days_remaining": (
            predicted_day - current_day
        )
    }

    return history, forecast, info


if __name__ == "__main__":

    import matplotlib.pyplot as plt

    df = pd.read_csv(
        "data/synthetic_ro_fleet.csv"
    )

    unit = df[
        df["unit_id"] == "RO-01"
    ]

    day = 20
    horizon = 30

    history, forecast, info = adaptive_forecast(
        unit,
        current_day=day,
        horizon=horizon
    )

    print("\nBIOFOULTWIN | ADAPTIVE DIGITAL TWIN")
    print("=" * 50)

    for key, value in info.items():
        print(f"{key}: {value:.4f}")

    forecast.to_csv(
        "data/RO-01_adaptive_forecast.csv",
        index=False
    )

    fig, axes = plt.subplots(
        2, 1,
        figsize=(12, 8),
        sharex=True
    )

    columns = [
        ("normalized_flux", 0.90),
        ("relative_channel_dp", 1.15)
    ]

    future = unit[
        (unit["day"] > day)
        & (unit["day"] <= day + horizon)
    ]

    for ax, (column, threshold) in zip(
        axes, columns
    ):

        ax.plot(
            history["day"],
            history[column],
            color="royalblue",
            label="Available observations"
        )

        ax.plot(
            forecast["day"],
            forecast[column],
            "--",
            color="teal",
            linewidth=2,
            label="Adaptive forecast"
        )

        ax.plot(
            future["day"],
            future[column],
            color="gray",
            alpha=0.7,
            label="Held-out observations"
        )

        ax.axhline(
            threshold,
            color="red",
            linestyle=":",
            label="Cleaning benchmark"
        )

        ax.axvline(
            day,
            color="black",
            linestyle="--"
        )

        ax.axvspan(
            day, day + horizon,
            color="teal",
            alpha=0.04
        )

        ax.set_ylabel(column.replace("_", " "))
        ax.grid(alpha=0.2)
        ax.legend(fontsize=8)

    axes[-1].set_xlabel("Operating days")

    fig.suptitle(
        "BioFoulTwin | Adaptive Forecast vs Observations"
    )

    plt.tight_layout()

    plt.savefig(
        "data/RO-01_adaptive_forecast.png",
        dpi=200
    )

    plt.close()

    print("\nAdaptive forecast saved.")
