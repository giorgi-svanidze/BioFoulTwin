"""CUSUM early-warning detection for synthetic RO data.

Initial demonstration settings.
Control limits require independent calibration and testing.
"""

import numpy as np
import pandas as pd


def cusum(values, k=0.5, h=8.0):
    """Calculate one-sided cumulative sum scores."""

    scores = np.zeros(len(values))
    cumulative = 0.0

    for i, value in enumerate(values):
        cumulative = max(0.0, cumulative + value - k)
        scores[i] = cumulative

    alerts = scores > h

    return scores, alerts


def detect_fouling(df, k=0.5, h=8.0):
    """Monitor individual RO units."""

    results = []

    for unit, group in df.groupby("unit_id"):

        group = group.sort_values("day").copy()

        # Known clean operating references
        flux_reference = 1.0
        dp_reference = 1.0

        # Noise assumptions from synthetic generator
        flux_sigma = 0.005

        dp_sigma = (
            0.005
            / group["baseline_channel_dp_bar"].iloc[0]
        )

        # Positive values represent deterioration
        flux_deviation = (
            flux_reference - group["normalized_flux"]
        ) / flux_sigma

        dp_deviation = (
            group["relative_channel_dp"] - dp_reference
        ) / dp_sigma

        flux_score, flux_alert = cusum(
            flux_deviation.to_numpy(), k, h
        )

        dp_score, dp_alert = cusum(
            dp_deviation.to_numpy(), k, h
        )

        group["flux_cusum"] = flux_score
        group["dp_cusum"] = dp_score

        group["early_warning"] = flux_alert | dp_alert

        # Conventional benchmark
        group["conventional_alert"] = (
            (group["normalized_flux"] <= 0.90)
            | (group["relative_channel_dp"] >= 1.15)
        )

        results.append(group)

    return pd.concat(results, ignore_index=True)


def summarize_alerts(df):
    """Compare first alert dates for each RO unit."""

    summary = []

    for unit, group in df.groupby("unit_id"):

        early = group.loc[
            group["early_warning"], "day"
        ]

        conventional = group.loc[
            group["conventional_alert"], "day"
        ]

        early_day = early.min() if len(early) else np.nan

        conventional_day = (
            conventional.min()
            if len(conventional)
            else np.nan
        )

        lead_time = conventional_day - early_day

        summary.append({
            "unit_id": unit,
            "early_warning_day": early_day,
            "conventional_alert_day": conventional_day,
            "lead_time_days": lead_time
        })

    return pd.DataFrame(summary)


if __name__ == "__main__":

    df = pd.read_csv("data/synthetic_ro_fleet.csv")

    detected = detect_fouling(df)
    summary = summarize_alerts(detected)

    detected.to_csv(
        "data/fleet_alerts.csv",
        index=False
    )

    summary.to_csv(
        "data/alert_summary.csv",
        index=False
    )

    comparable = summary.dropna(
        subset=["lead_time_days"]
    )

    print("Early-warning analysis completed.")
    print("\nAlert summary:")
    print(summary.to_string(index=False))

    print("\nFleet results:")

    print(
        "Units with early-warning alerts:",
        summary["early_warning_day"].notna().sum()
    )

    print(
        "Units crossing conventional thresholds:",
        summary["conventional_alert_day"].notna().sum()
    )

    print(
        "Units with comparable alert dates:",
        len(comparable)
    )

    print(
        "Units detected earlier:",
        (comparable["lead_time_days"] > 0).sum()
    )

    print(
        "Average comparable lead time:",
        round(comparable["lead_time_days"].mean(), 2),
        "days"
    )

    print("\nResults saved in data/.")
