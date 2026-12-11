"""Rolling-origin forecast evaluation for BioFoulTwin.

Compares the mechanistic model against persistence
and linear extrapolation using synthetic observations.
"""

import numpy as np
import pandas as pd

from src.digital_twin import forecast_unit
from src.adaptive_twin import adaptive_forecast


def threshold_day(df):

    crossings = df.loc[
        (df["normalized_flux"] <= 0.90)
        | (df["relative_channel_dp"] >= 1.15),
        "day"
    ]

    return (
        crossings.min()
        if not crossings.empty else np.nan
    )


def baseline_forecast(history, day, horizon, method):

    recent = history.tail(7)

    future_days = np.arange(
        day + 1, day + horizon + 1
    )

    result = {"day": future_days}

    for column in [
        "normalized_flux",
        "relative_channel_dp"
    ]:

        last = history[column].iloc[-1]

        if method == "Persistence":

            predicted = np.full(
                horizon, last
            )

        else:

            slope = np.polyfit(
                recent["day"],
                recent[column],
                1
            )[0]

            predicted = (
                last + slope
                * (future_days - day)
            )

        result[column] = np.maximum(
            predicted, 0.01
        )

    return pd.DataFrame(result)


def evaluate_forecasts(df, horizon=30):

    records = []

    origins = [
        10, 20, 30, 45, 60, 90, 120
    ]

    for unit, group in df.groupby("unit_id"):

        group = group.sort_values("day")

        actual_crossing = threshold_day(group)

        for day in origins:

            history = group[
                group["day"] <= day
            ]

            future = group[
                (group["day"] > day)
                & (group["day"] <= day + horizon)
            ]

            if len(future) != horizon:
                continue

            _, physics, info = forecast_unit(
                group,
                current_day=day,
                horizon=horizon
            )

            _, adaptive, _ = adaptive_forecast(
                group,
                current_day=day,
                horizon=horizon
            )

            forecasts = {
                "Adaptive Twin": adaptive[
                    adaptive["day"] > day
                ],
                "BioFoulTwin": physics[
                    physics["day"] > day
                ],
                "Persistence": baseline_forecast(
                    history, day, horizon,
                    "Persistence"
                ),
                "Linear": baseline_forecast(
                    history, day, horizon,
                    "Linear"
                )
            }

            for method, prediction in forecasts.items():

                merged = future.merge(
                    prediction[
                        [
                            "day",
                            "normalized_flux",
                            "relative_channel_dp"
                        ]
                    ],
                    on="day",
                    suffixes=("_actual", "_pred")
                )

                flux_error = (
                    merged["normalized_flux_pred"]
                    - merged["normalized_flux_actual"]
                )

                pressure_error = (
                    merged["relative_channel_dp_pred"]
                    - merged["relative_channel_dp_actual"]
                )

                flux_mae = np.abs(
                    flux_error
                ).mean()

                pressure_mae = np.abs(
                    pressure_error
                ).mean()

                predicted_crossing = threshold_day(
                    prediction
                )

                # Threshold prediction is only
                # evaluated before the first alarm.
                eligible = (
                    pd.isna(actual_crossing)
                    or actual_crossing > day
                )

                actual_event = (
                    eligible
                    and pd.notna(actual_crossing)
                    and actual_crossing <= day + horizon
                )

                predicted_event = (
                    eligible
                    and pd.notna(predicted_crossing)
                )

                crossing_error = (
                    predicted_crossing
                    - actual_crossing
                    if actual_event and predicted_event
                    else np.nan
                )

                records.append({
                    "unit_id": unit,
                    "forecast_origin": day,
                    "method": method,
                    "flux_mae": flux_mae,
                    "pressure_mae": pressure_mae,
                    "eligible_threshold_forecast": eligible,
                    "actual_event": actual_event,
                    "predicted_event": predicted_event,
                    "actual_threshold_day": actual_crossing,
                    "predicted_threshold_day": predicted_crossing,
                    "threshold_error_days": crossing_error,
                    "threshold_absolute_error": abs(
                        crossing_error
                    )
                })

    return pd.DataFrame(records)


if __name__ == "__main__":

    df = pd.read_csv(
        "data/synthetic_ro_fleet.csv"
    )

    results = evaluate_forecasts(df)

    rows = []

    for method, group in results.groupby("method"):

        eligible = group[
            group["eligible_threshold_forecast"]
        ]

        actual = eligible["actual_event"]
        predicted = eligible["predicted_event"]

        tp = int((actual & predicted).sum())
        fp = int((~actual & predicted).sum())
        fn = int((actual & ~predicted).sum())
        tn = int((~actual & ~predicted).sum())

        rows.append({
            "method": method,
            "forecasts": len(group),
            "flux_mae": group["flux_mae"].mean(),
            "pressure_mae": group["pressure_mae"].mean(),
            "threshold_mae_days": (
                eligible["threshold_absolute_error"]
                .mean()
            ),
            "threshold_bias_days": (
                eligible["threshold_error_days"]
                .mean()
            ),
            "threshold_true_positives": tp,
            "threshold_false_positives": fp,
            "threshold_false_negatives": fn,
            "threshold_true_negatives": tn,
            "threshold_recall": (
                tp / (tp + fn)
                if tp + fn else np.nan
            )
        })

    summary = pd.DataFrame(rows)

    results.to_csv(
        "data/adaptive_forecast_evaluation.csv",
        index=False
    )

    summary.to_csv(
        "data/adaptive_forecast_comparison.csv",
        index=False
    )

    print("\nBIOFOULTWIN | FORECAST EVALUATION")
    print("=" * 60)

    print(
        summary.set_index("method")
        .T.round(4).to_string()
    )

    print("\nForecast evaluation completed.")
    print(f"Total forecasts: {len(results)}")

