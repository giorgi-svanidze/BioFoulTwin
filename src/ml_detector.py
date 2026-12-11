"""Isolation Forest benchmark for BioFoulTwin.

Training, threshold calibration and testing use
separate synthetic simulations.

Only observable sensor features are used for prediction.
"""

import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest

from src.stress_test import generate_stress_data
from src.diagnostics import diagnose


FEATURES = [
    "normalized_flux",
    "relative_channel_dp",
    "flux_mean_7d",
    "pressure_mean_7d",
    "flux_change_7d",
    "pressure_change_7d"
]


def create_features(df):

    df = df.sort_values(
        ["unit_id", "day"]
    ).copy()

    groups = df.groupby("unit_id")

    # Trailing averages use only current
    # and previous measurements.
    df["flux_mean_7d"] = groups[
        "normalized_flux"
    ].transform(
        lambda x: x.rolling(
            7, min_periods=1
        ).mean()
    )

    df["pressure_mean_7d"] = groups[
        "relative_channel_dp"
    ].transform(
        lambda x: x.rolling(
            7, min_periods=1
        ).mean()
    )

    df["flux_change_7d"] = groups[
        "normalized_flux"
    ].diff(7).fillna(0)

    df["pressure_change_7d"] = groups[
        "relative_channel_dp"
    ].diff(7).fillna(0)

    return df


def train_model(df):

    healthy = df[
        df["scenario"] == "healthy"
    ]

    model = IsolationForest(
        n_estimators=200,
        max_samples=256,
        random_state=42,
        n_jobs=-1
    )

    model.fit(healthy[FEATURES])

    return model


def anomaly_scores(model, df):

    # Higher scores indicate more
    # abnormal operating conditions.
    return -model.score_samples(
        df[FEATURES]
    )


def summarize_method(df, alert_column, name):

    records = []

    for unit, group in df.groupby("unit_id"):

        actual = group["true_fouling"].any()

        alerts = group.loc[
            group[alert_column], "day"
        ]

        conventional = group.loc[
            group["conventional_alert"], "day"
        ]

        truth = group.loc[
            group["true_fouling"], "day"
        ]

        alert_day = (
            alerts.min()
            if not alerts.empty else np.nan
        )

        conventional_day = (
            conventional.min()
            if not conventional.empty else np.nan
        )

        truth_day = (
            truth.min()
            if not truth.empty else np.nan
        )

        records.append({
            "method": name,
            "unit_id": unit,
            "scenario": group["scenario"].iloc[0],
            "actual_fouling": actual,
            "alert_detected": not alerts.empty,
            "alert_day": alert_day,
            "true_fouling_day": truth_day,
            "conventional_alert_day": conventional_day,
            "lead_time_days": conventional_day - alert_day
        })

    return pd.DataFrame(records)


def calculate_metrics(summary):

    actual = summary["actual_fouling"]
    predicted = summary["alert_detected"]

    tp = int((actual & predicted).sum())
    fp = int((~actual & predicted).sum())
    tn = int((~actual & ~predicted).sum())
    fn = int((actual & ~predicted).sum())

    lead = summary.loc[
        actual & predicted,
        "lead_time_days"
    ].dropna()

    timely = (
        actual
        & predicted
        & (
            summary["alert_day"]
            >= summary["true_fouling_day"]
        )
        & (
            summary["conventional_alert_day"].isna()
            | (
                summary["alert_day"]
                < summary["conventional_alert_day"]
            )
        )
    )

    return {
        "true_positives": tp,
        "false_positives": fp,
        "true_negatives": tn,
        "false_negatives": fn,
        "precision": tp / (tp + fp) if tp + fp else np.nan,
        "recall": tp / (tp + fn) if tp + fn else np.nan,
        "false_positive_rate": fp / (fp + tn),
        "timely_detection_rate": timely.sum() / actual.sum(),
        "median_lead_time_days": lead.median()
    }


if __name__ == "__main__":

    print("Generating training simulations...")

    training = create_features(
        generate_stress_data(
            runs_per_scenario=100,
            seed=3001
        )
    )

    print("Training Isolation Forest...")

    model = train_model(training)

    print("Calibrating anomaly threshold...")

    calibration = create_features(
        generate_stress_data(
            runs_per_scenario=100,
            seed=3002
        )
    )

    healthy = calibration.loc[
        calibration["scenario"] == "healthy"
    ].copy()

    healthy["ml_score"] = anomaly_scores(
        model, healthy
    )

    # Calibrate against the maximum score
    # across each healthy 180-day simulation.
    healthy_max = healthy.groupby(
        "unit_id"
    )["ml_score"].max()

    threshold = np.quantile(
        healthy_max, 0.95
    )

    print(f"ML threshold: {threshold:.4f}")

    print("Generating independent test simulations...")

    testing = create_features(
        generate_stress_data(
            runs_per_scenario=100,
            seed=3003
        )
    )

    testing = diagnose(testing)

    testing["ml_anomaly_score"] = anomaly_scores(
        model, testing
    )

    testing["ml_alert"] = (
        testing["ml_anomaly_score"] > threshold
    )

    methods = {
        "CUSUM": "cusum_alert",
        "Cross-signal": "suspected_biofouling",
        "Isolation Forest": "ml_alert"
    }

    comparisons = []
    all_details = []

    for name, column in methods.items():

        summary = summarize_method(
            testing, column, name
        )

        metrics = calculate_metrics(summary)
        metrics["method"] = name

        comparisons.append(metrics)
        all_details.append(summary)

    comparison = pd.DataFrame(
        comparisons
    ).set_index("method")

    details = pd.concat(
        all_details, ignore_index=True
    )

    scenario_rates = details.pivot_table(
        index="scenario",
        columns="method",
        values="alert_detected",
        aggfunc="mean"
    )

    print("\nBIOFOULTWIN | MODEL COMPARISON")
    print("=" * 65)
    print(comparison.T.round(3).to_string())

    print("\nALARM RATES BY SCENARIO")
    print("=" * 65)
    print(scenario_rates.round(3).to_string())

    comparison.to_csv(
        "data/ml_model_comparison.csv"
    )

    details.to_csv(
        "data/ml_test_details.csv",
        index=False
    )

    scenario_rates.to_csv(
        "data/ml_scenario_comparison.csv"
    )

    print("\nMachine learning benchmark completed.")
