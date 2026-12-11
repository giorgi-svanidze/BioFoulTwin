"""CUSUM early-warning detection for RO membrane fouling.

Initial proof-of-concept detector.
Thresholds are illustrative and require calibration.
"""

import numpy as np
import pandas as pd


def cusum(values, baseline=1.0, k=0.005,
          direction="down"):
    """Calculate one-sided cumulative deviations."""

    if direction not in ("up", "down"):
        raise ValueError("Direction must be up or down.")

    values = np.asarray(values, dtype=float)
    scores = np.zeros(len(values))
    cumulative = 0.0

    for i, value in enumerate(values):

        if direction == "down":
            deviation = baseline - value
        else:
            deviation = value - baseline

        cumulative = max(
            0.0,
            cumulative + deviation - k
        )

        scores[i] = cumulative

    return scores


def detect_fouling(
    df,
    flux_k=0.005,
    flux_h=0.05,
    pressure_k=0.02,
    pressure_h=0.10
):
    """Apply CUSUM and conventional threshold detection."""

    results = []

    for unit, group in df.groupby("unit_id"):

        group = group.sort_values("day").copy()

        group["flux_cusum"] = cusum(
            group["normalized_flux"],
            k=flux_k,
            direction="down"
        )

        group["pressure_cusum"] = cusum(
            group["relative_channel_dp"],
            k=pressure_k,
            direction="up"
        )

        # Conventional cleaning benchmarks
        group["conventional_alert"] = (
            (group["normalized_flux"] <= 0.90)
            |
            (group["relative_channel_dp"] >= 1.15)
        )

        # Statistical early-warning detection
        group["cusum_alert"] = (
            (group["flux_cusum"] > flux_h)
            |
            (group["pressure_cusum"] > pressure_h)
        )

        group["status"] = np.select(
            [
                group["conventional_alert"],
                group["cusum_alert"]
            ],
            [
                "Critical",
                "Early Warning"
            ],
            default="Normal"
        )

        results.append(group)

    return pd.concat(
        results,
        ignore_index=True
    )


def first_alert_day(group, column):
    """Return the first alert day, if an alert exists."""

    alerts = group.loc[group[column], "day"]

    if alerts.empty:
        return np.nan

    return alerts.min()


def summarize_alerts(df):
    """Compare statistical and conventional alert timing."""

    summary = []

    for unit, group in df.groupby("unit_id"):

        early_day = first_alert_day(
            group,
            "cusum_alert"
        )

        conventional_day = first_alert_day(
            group,
            "conventional_alert"
        )

        lead_time = (
            conventional_day - early_day
        )

        summary.append({
            "unit_id": unit,
            "cusum_alert_day": early_day,
            "conventional_alert_day": conventional_day,
            "lead_time_days": lead_time
        })

    return pd.DataFrame(summary)


if __name__ == "__main__":

    df = pd.read_csv(
        "data/synthetic_ro_fleet.csv"
    )

    detected = detect_fouling(df)
    summary = summarize_alerts(detected)

    detected.to_csv(
        "data/fleet_with_alerts.csv",
        index=False
    )

    summary.to_csv(
        "data/alert_summary.csv",
        index=False
    )

    print("\nBIOFOULTWIN | EARLY-WARNING RESULTS")
    print("=" * 60)
    print(summary.to_string(index=False))

    comparable = summary.dropna(
        subset=["lead_time_days"]
    )

    print("\nFLEET SUMMARY")
    print("=" * 60)

    print(f"Total units: {len(summary)}")

    print(
        "Units with CUSUM alerts: "
        f"{summary['cusum_alert_day'].notna().sum()}"
    )

    print(
        "Units crossing conventional thresholds: "
        f"{summary['conventional_alert_day'].notna().sum()}"
    )

    print(
        "Units with earlier CUSUM alerts: "
        f"{(comparable['lead_time_days'] > 0).sum()}"
    )

    print(
        "Mean lead time: "
        f"{comparable['lead_time_days'].mean():.2f} days"
    )

    print(
        "Median lead time: "
        f"{comparable['lead_time_days'].median():.2f} days"
    )

    print("\nResults saved in data/.")

