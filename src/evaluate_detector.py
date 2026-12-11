"""CUSUM calibration and independent testing."""

import itertools
import numpy as np
import pandas as pd


def prepare_data(df):

    df = df.sort_values(
        ["unit_id", "day"]
    )

    groups = list(df.groupby("unit_id"))

    return {
        "ids": [name for name, _ in groups],
        "scenarios": np.array([
            g["scenario"].iloc[0]
            for _, g in groups
        ]),
        "flux": np.stack([
            g["normalized_flux"].to_numpy()
            for _, g in groups
        ]),
        "pressure": np.stack([
            g["relative_channel_dp"].to_numpy()
            for _, g in groups
        ]),
        "truth": np.stack([
            g["true_fouling"].to_numpy()
            for _, g in groups
        ])
    }


def cusum_matrix(values, k, direction):

    scores = np.zeros_like(values)

    cumulative = np.zeros(
        values.shape[0]
    )

    for day in range(values.shape[1]):

        if direction == "down":
            deviation = 1 - values[:, day]
        else:
            deviation = values[:, day] - 1

        cumulative = np.maximum(
            0, cumulative + deviation - k
        )

        scores[:, day] = cumulative

    return scores


def first_day(flags):

    return np.where(
        flags.any(axis=1),
        flags.argmax(axis=1),
        np.nan
    )


def safe_divide(a, b):

    return a / b if b else np.nan


def evaluate(data, fk, fh, pk, ph):

    flux_scores = cusum_matrix(
        data["flux"], fk, "down"
    )

    pressure_scores = cusum_matrix(
        data["pressure"], pk, "up"
    )

    alerts = (
        (flux_scores > fh)
        | (pressure_scores > ph)
    )

    conventional = (
        (data["flux"] <= 0.90)
        | (data["pressure"] >= 1.15)
    )

    alert_day = first_day(alerts)
    conventional_day = first_day(conventional)
    truth_day = first_day(data["truth"])

    actual = data["truth"].any(axis=1)
    predicted = alerts.any(axis=1)

    tp = int((actual & predicted).sum())
    fp = int((~actual & predicted).sum())
    tn = int((~actual & ~predicted).sum())
    fn = int((actual & ~predicted).sum())

    premature = (
        actual
        & predicted
        & (alert_day < truth_day)
    )

    timely = (
        actual
        & predicted
        & (alert_day >= truth_day)
        & (
            np.isnan(conventional_day)
            | (alert_day < conventional_day)
        )
    )

    lead = conventional_day - alert_day

    comparable = (
        actual
        & predicted
        & np.isfinite(conventional_day)
    )

    # Exclude sensor drift from ordinary noise FPR.
    # Drift is evaluated separately as a challenge.
    stable = np.isin(
        data["scenarios"],
        [
            "healthy",
            "sensor_spike",
            "temperature_variation"
        ]
    )

    drift = (
        data["scenarios"] == "sensor_drift"
    )

    metrics = {
        "flux_k": fk,
        "flux_h": fh,
        "pressure_k": pk,
        "pressure_h": ph,
        "precision": safe_divide(tp, tp + fp),
        "recall": safe_divide(tp, tp + fn),
        "false_positive_rate": safe_divide(
            fp, fp + tn
        ),
        "stable_false_alarm_rate": (
            predicted[stable].mean()
        ),
        "drift_alarm_rate": (
            predicted[drift].mean()
        ),
        "premature_alarm_rate": safe_divide(
            premature.sum(), actual.sum()
        ),
        "timely_detection_rate": safe_divide(
            timely.sum(), actual.sum()
        ),
        "median_lead_time_days": (
            np.median(lead[comparable])
            if comparable.any() else np.nan
        ),
        "comparable_cases": comparable.sum()
    }

    details = pd.DataFrame({
        "unit_id": data["ids"],
        "scenario": data["scenarios"],
        "actual_fouling": actual,
        "alert_detected": predicted,
        "true_fouling_day": truth_day,
        "cusum_alert_day": alert_day,
        "conventional_alert_day": conventional_day,
        "lead_time_days": lead,
        "premature_alert": premature,
        "timely_detection": timely
    })

    return metrics, details


if __name__ == "__main__":

    calibration = prepare_data(
        pd.read_csv(
            "data/calibration_scenarios.csv"
        )
    )

    testing = prepare_data(
        pd.read_csv(
            "data/test_scenarios.csv"
        )
    )

    original = (0.005, 0.05, 0.02, 0.10)

    original_metrics, _ = evaluate(
        testing, *original
    )

    grid = itertools.product(
        [0.005, 0.01, 0.02],
        [0.05, 0.10, 0.20],
        [0.01, 0.02, 0.04],
        [0.10, 0.20, 0.40]
    )

    results = []

    for parameters in grid:

        metrics, _ = evaluate(
            calibration, *parameters
        )

        results.append(metrics)

    results = pd.DataFrame(results)

    results.to_csv(
        "data/calibration_results.csv",
        index=False
    )

    # Target: no more than 5% false alarms
    # in stable and temporary-noise scenarios.
    eligible = results[
        results["stable_false_alarm_rate"] <= 0.05
    ]

    if eligible.empty:

        print("No settings met the false-alarm target.")

        eligible = results.sort_values(
            "stable_false_alarm_rate"
        ).head(1)

    best = eligible.sort_values(
        [
            "timely_detection_rate",
            "recall",
            "median_lead_time_days"
        ],
        ascending=False
    ).iloc[0]

    selected = (
        best["flux_k"],
        best["flux_h"],
        best["pressure_k"],
        best["pressure_h"]
    )

    test_metrics, details = evaluate(
        testing, *selected
    )

    comparison = pd.DataFrame(
        [original_metrics, test_metrics],
        index=["Original", "Calibrated"]
    )

    comparison.to_csv(
        "data/detector_comparison.csv"
    )

    details.to_csv(
        "data/test_detection_results.csv",
        index=False
    )

    print("\nSELECTED CUSUM PARAMETERS")
    print("=" * 50)
    print(best[[
        "flux_k",
        "flux_h",
        "pressure_k",
        "pressure_h"
    ]].to_string())

    print("\nINDEPENDENT TEST RESULTS")
    print("=" * 50)
    print(comparison.T.round(3).to_string())

    print("\nALARM RATE BY SCENARIO")
    print("=" * 50)
    print(
        details.groupby("scenario")[
            "alert_detected"
        ].mean().round(3)
    )

    print("\nEvaluation completed.")

