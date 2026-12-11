"""Cross-signal diagnostic analysis for RO systems.

Diagnostic outputs are hypotheses, not confirmed
identification of physical fouling mechanisms.
"""

import numpy as np
import pandas as pd

from src.detector import detect_fouling


def diagnose(df):

    result = detect_fouling(df)

    flux_alarm = result["flux_cusum"] > 0.10
    pressure_alarm = result["pressure_cusum"] > 0.20

    result["flux_alarm"] = flux_alarm
    result["pressure_alarm"] = pressure_alarm

    result["suspected_biofouling"] = (
        flux_alarm & pressure_alarm
    )

    result["diagnosis"] = np.select(
        [
            flux_alarm & pressure_alarm,
            flux_alarm & ~pressure_alarm,
            ~flux_alarm & pressure_alarm
        ],
        [
            "Suspected biofouling",
            "Flux anomaly - investigate",
            "Pressure anomaly - investigate"
        ],
        default="Normal"
    )

    return result


def evaluate_diagnostics(df):

    records = []

    for unit, group in df.groupby("unit_id"):

        group = group.sort_values("day")

        alerts = group.loc[
            group["suspected_biofouling"],
            "day"
        ]

        conventional = group.loc[
            group["conventional_alert"],
            "day"
        ]

        truth = group.loc[
            group["true_fouling"],
            "day"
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

        actual = not truth.empty
        predicted = not alerts.empty

        timely = (
            actual
            and predicted
            and alert_day >= truth_day
            and (
                np.isnan(conventional_day)
                or alert_day < conventional_day
            )
        )

        records.append({
            "unit_id": unit,
            "scenario": group["scenario"].iloc[0],
            "actual_fouling": actual,
            "generic_alert": group["cusum_alert"].any(),
            "suspected_biofouling": predicted,
            "diagnostic_alert_day": alert_day,
            "conventional_alert_day": conventional_day,
            "true_fouling_day": truth_day,
            "lead_time_days": (
                conventional_day - alert_day
            ),
            "timely_detection": timely
        })

    return pd.DataFrame(records)


if __name__ == "__main__":

    from src.evaluation_data import (
        generate_evaluation_data
    )

    # New independent simulations.
    # Previously used test data informed this design.
    df = generate_evaluation_data(seed=789)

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

    print("\nBIOFOULTWIN | DIAGNOSTIC EVALUATION")
    print("=" * 50)

    print(f"True positives:  {tp}")
    print(f"False positives: {fp}")
    print(f"True negatives:  {tn}")
    print(f"False negatives: {fn}")

    print(f"\nPrecision: {precision:.2%}")
    print(f"Recall: {recall:.2%}")
    print(f"False-positive rate: {fpr:.2%}")

    timely_rate = (
        summary["timely_detection"].sum()
        / actual.sum()
    )

    print(f"Timely detection: {timely_rate:.2%}")

    print(
        "Median lead time: "
        f"{comparable.median():.2f} days"
    )

    print("\nALARM RATES BY SCENARIO")

    print(
        summary.groupby("scenario")[
            ["generic_alert", "suspected_biofouling"]
        ].mean().round(3).to_string()
    )

    summary.to_csv(
        "data/diagnostic_evaluation.csv",
        index=False
    )

    print("\nDiagnostic evaluation saved.")

