"""Comparative forecasting workspace."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.digital_twin import forecast_unit
from src.adaptive_twin import adaptive_forecast


@st.cache_data
def run_forecast(group, day, horizon, model):

    if model == "Adaptive Twin":
        return adaptive_forecast(
            group, day, horizon
        )

    return forecast_unit(
        group, day, horizon
    )


def render_prediction(fleet):

    st.caption(
        "Explore conditional forecasts using only "
        "measurements available at the selected date."
    )

    a, b, c = st.columns(3)

    unit = a.selectbox(
        "Membrane unit",
        sorted(fleet["unit_id"].unique())
    )

    day = b.slider(
        "Forecast origin",
        10, 149, 20
    )

    horizon = c.slider(
        "Prediction horizon",
        7, 30, 30
    )

    group = fleet.loc[
        fleet["unit_id"] == unit
    ].sort_values("day")

    history = group.loc[
        group["day"] <= day
    ]

    future = group.loc[
        (group["day"] > day)
        & (group["day"] <= day + horizon)
    ]

    st.subheader("Forecasting models")

    models = st.multiselect(
        "Models to compare",
        ["Original Twin", "Adaptive Twin"],
        default=["Original Twin", "Adaptive Twin"]
    )

    reveal = st.toggle(
        "Reveal future simulated observations",
        value=False
    )

    forecasts = {}
    parameters = {}

    for model in models:

        try:

            _, prediction, info = run_forecast(
                group, day, horizon, model
            )

            forecasts[model] = prediction
            parameters[model] = info

        except (ValueError, RuntimeError) as error:

            st.warning(
                f"{model} unavailable: {error}"
            )

    if not forecasts:
        st.info("Select an available forecasting model.")
        return

    observed_crossing = (
        (history["normalized_flux"] <= 0.90)
        | (history["relative_channel_dp"] >= 1.15)
    ).any()

    if observed_crossing:

        st.warning(
            "A conventional benchmark has already "
            "been reached in the observed history. "
            "Forecasts describe future trajectories, "
            "not remaining time to the first crossing."
        )

    cols = st.columns(len(forecasts))

    for col, (model, info) in zip(
        cols, parameters.items()
    ):

        crossing = info["predicted_threshold_day"]

        if observed_crossing:

            label = "Already observed"

        elif pd.notna(crossing):

            label = f"Day {int(crossing)}"

        else:

            label = "Not predicted"

        col.metric(
            f"{model} · threshold",
            label
        )

    colors = {
        "Original Twin": "#0D9488",
        "Adaptive Twin": "#9333EA"
    }

    for column, title, threshold in [
        (
            "normalized_flux",
            "Normalized permeate flux",
            0.90
        ),
        (
            "relative_channel_dp",
            "Relative channel pressure drop",
            1.15
        )
    ]:

        fig = go.Figure()

        fig.add_scatter(
            x=history["day"],
            y=history[column],
            name="Observed history",
            line=dict(
                color="#2563EB",
                width=2.5
            )
        )

        for model, prediction in forecasts.items():

            fig.add_scatter(
                x=prediction["day"],
                y=prediction[column],
                name=model,
                line=dict(
                    color=colors[model],
                    dash="dash",
                    width=2.5
                )
            )

        if reveal:

            fig.add_scatter(
                x=future["day"],
                y=future[column],
                name="Held-out observations",
                line=dict(
                    color="#94A3B8",
                    width=2
                )
            )

        fig.add_vrect(
            x0=day,
            x1=day+horizon,
            fillcolor="#0D9488",
            opacity=0.04,
            line_width=0
        )

        fig.add_hline(
            y=threshold,
            line_color="#DC2626",
            line_dash="dot"
        )

        fig.add_vline(
            x=day,
            line_color="#64748B",
            line_dash="dash"
        )

        fig.update_layout(
            title=title,
            height=400,
            paper_bgcolor="white",
            plot_bgcolor="white",
            font=dict(color="#102638"),
            xaxis_title="Operating day",
            yaxis_tickformat=".0%",
            legend=dict(orientation="h")
        )

        fig.update_yaxes(gridcolor="#E2E8F0")

        st.plotly_chart(
            fig, use_container_width=True
        )

    if reveal:

        st.subheader("Held-out forecast accuracy")

        rows = []

        for model, prediction in forecasts.items():

            merged = future.merge(
                prediction,
                on="day",
                suffixes=("_actual", "_pred")
            )

            rows.append({
                "Model": model,
                "Flux MAE": np.mean(abs(
                    merged["normalized_flux_actual"]
                    - merged["normalized_flux_pred"]
                )),
                "Pressure MAE": np.mean(abs(
                    merged["relative_channel_dp_actual"]
                    - merged["relative_channel_dp_pred"]
                ))
            })

        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            use_container_width=True
        )

        st.caption(
            "Future observations are used only "
            "for retrospective evaluation."
        )

    with st.expander("Model coefficients"):

        for model, info in parameters.items():

            st.markdown(f"**{model}**")

            st.json({
                key: float(value)
                if pd.notna(value) else None
                for key, value in info.items()
            })

    st.warning(
        "Forecasts are conditional on simplified "
        "fouling assumptions. Prediction uncertainty "
        "has not been calibrated. Do not use these "
        "forecasts for real industrial control."
    )
