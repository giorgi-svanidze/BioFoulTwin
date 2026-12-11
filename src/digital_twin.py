"""Conditional biofilm state estimation and forecasting.

This prototype assumes biofouling is the dominant
mechanism. Parameters are illustrative and uncalibrated.
"""

import numpy as np
import pandas as pd

from src.biofilm_model import simulate_biofilm
from src.membrane_model import membrane_performance


def estimate_state(
    df,
    alpha=0.5,
    beta=1.0,
    window=7
):

    result = df.sort_values("day").copy()

    nf = result["normalized_flux"].clip(
        lower=0.01
    )

    dp = result["relative_channel_dp"]

    # Invert membrane performance equations.
    result["biomass_from_flux"] = (
        (1 / nf - 1) / alpha
    ).clip(lower=0)

    result["biomass_from_pressure"] = (
        (dp - 1) / beta
    ).clip(lower=0)

    # Causal smoothing: only past and current data.
    flux_estimate = result[
        "biomass_from_flux"
    ].rolling(
        window, min_periods=1
    ).mean()

    pressure_estimate = result[
        "biomass_from_pressure"
    ].rolling(
        window, min_periods=1
    ).mean()

    result["estimated_biomass"] = (
        0.5 * flux_estimate
        + 0.5 * pressure_estimate
    )

    result["signal_disagreement"] = abs(
        flux_estimate - pressure_estimate
    )

    return result


def estimate_growth_rate(
    history,
    default=0.15,
    b=0.04,
    X_max=1.0
):

    # Estimate growth from the latest observations.
    recent = history.tail(14)

    x = recent[
        "estimated_biomass"
    ].to_numpy()

    t = recent["day"].to_numpy()

    valid = (
        (x > 0.005)
        & (x < 0.8 * X_max)
    )

    if valid.sum() < 5:
        return default

    slope = np.polyfit(
        t[valid],
        np.log(x[valid]),
        1
    )[0]

    # Approximate correction for logistic growth
    # limitation and decay.
    capacity_factor = (
        1 - np.mean(x[valid]) / X_max
    )

    mu = (
        slope + b
    ) / max(capacity_factor, 0.05)

    return float(
        np.clip(mu, 0.04, 0.40)
    )


def forecast_unit(
    df,
    current_day,
    horizon=30,
    alpha=0.5,
    beta=1.0
):

    # Prevent future-data leakage.
    history = df[
        df["day"] <= current_day
    ].copy()

    if history.empty:
        raise ValueError("No historical observations.")

    history = estimate_state(
        history,
        alpha=alpha,
        beta=beta
    )

    X0 = float(
        history["estimated_biomass"].iloc[-1]
    )

    X0 = np.clip(X0, 0.0001, 1.0)

    mu = estimate_growth_rate(history)

    time, biomass = simulate_biofilm(
        days=horizon,
        X0=X0,
        mu=mu,
        X_max=1.0,
        b=0.04
    )

    forecast = membrane_performance(
        biomass,
        J0=1.0,
        channel_dp0=1.0,
        alpha=alpha,
        beta=beta
    )

    forecast.insert(
        0, "day", time + current_day
    )

    forecast["relative_channel_dp"] = (
        forecast["channel_dp_bar"]
    )

    threshold_crossings = forecast.loc[
        (forecast["normalized_flux"] <= 0.90)
        |
        (forecast["relative_channel_dp"] >= 1.15),
        "day"
    ]

    predicted_day = (
        threshold_crossings.min()
        if not threshold_crossings.empty
        else np.nan
    )

    info = {
        "current_day": current_day,
        "estimated_biomass": X0,
        "estimated_growth_rate": mu,
        "signal_disagreement": float(
            history["signal_disagreement"].iloc[-1]
        ),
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

    unit = df[df["unit_id"] == "RO-01"]

    current_day = 20

    history, forecast, info = forecast_unit(
        unit,
        current_day=current_day,
        horizon=30
    )

    print("\nBIOFOULTWIN | PREDICTIVE DIGITAL TWIN")
    print("=" * 55)

    for key, value in info.items():
        print(f"{key}: {value:.4f}")

    forecast.to_csv(
        "data/RO-01_forecast.csv",
        index=False
    )

    fig, axes = plt.subplots(
        3, 1,
        figsize=(12, 10),
        sharex=True
    )

    # Historical observations and predictions.
    axes[0].plot(
        history["day"],
        history["normalized_flux"],
        label="Observed",
        color="royalblue"
    )

    axes[0].plot(
        forecast["day"],
        forecast["normalized_flux"],
        "--",
        color="teal",
        label="Forecast"
    )

    axes[0].axhline(
        0.90, color="red", linestyle=":"
    )

    axes[0].set_ylabel("Normalized flux")

    axes[1].plot(
        history["day"],
        history["relative_channel_dp"],
        color="royalblue"
    )

    axes[1].plot(
        forecast["day"],
        forecast["relative_channel_dp"],
        "--",
        color="teal"
    )

    axes[1].axhline(
        1.15, color="red", linestyle=":"
    )

    axes[1].set_ylabel("Relative channel DP")

    axes[2].plot(
        history["day"],
        history["estimated_biomass"],
        color="royalblue",
        label="Estimated biomass"
    )

    axes[2].plot(
        forecast["day"],
        forecast["biofilm_load"],
        "--",
        color="teal",
        label="Predicted biomass"
    )

    axes[2].set_ylabel("Relative biomass")
    axes[2].set_xlabel("Operating days")

    for ax in axes:

        ax.axvline(
            current_day,
            color="gray",
            linestyle="--"
        )

        ax.axvspan(
            current_day,
            current_day + 30,
            color="teal",
            alpha=0.05
        )

        ax.grid(alpha=0.2)

    axes[0].legend()
    axes[2].legend()

    fig.suptitle(
        "BioFoulTwin | Conditional Biofilm Forecast"
    )

    plt.tight_layout()

    plt.savefig(
        "data/RO-01_forecast.png",
        dpi=200
    )

    plt.close()

    print("\nForecast and graph saved.")

