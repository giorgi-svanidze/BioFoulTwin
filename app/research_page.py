"""Research results and model benchmarking."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


DATA = Path(__file__).resolve().parents[1] / "data"


def render_research():

    st.caption(
        "Computational experiments, independent synthetic "
        "testing and comparative model evaluation."
    )

    detection, forecasting, economics = st.tabs([
        "Anomaly detection",
        "Predictive modeling",
        "Cleaning economics"
    ])

    with detection:

        st.subheader("Detector calibration")

        path = DATA / "detector_comparison.csv"

        if path.exists():

            df = pd.read_csv(path)
            df = df.rename(
                columns={df.columns[0]: "Method"}
            )

            metrics = [
                "precision",
                "recall",
                "stable_false_alarm_rate",
                "timely_detection_rate"
            ]

            available = [
                m for m in metrics
                if m in df.columns
            ]

            if available:

                chart = df.melt(
                    id_vars="Method",
                    value_vars=available,
                    var_name="Metric",
                    value_name="Rate"
                )

                chart["Metric"] = (
                    chart["Metric"]
                    .str.replace("_", " ")
                    .str.title()
                )

                fig = px.bar(
                    chart,
                    x="Metric",
                    y="Rate",
                    color="Method",
                    barmode="group",
                    color_discrete_sequence=[
                        "#94A3B8", "#0D9488"
                    ]
                )

                fig.update_yaxes(
                    tickformat=".0%",
                    range=[0, 1.08]
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

        st.subheader("Advanced stress-test benchmark")

        path = DATA / "ml_model_comparison.csv"

        if path.exists():

            df = pd.read_csv(path)

            df = df.rename(
                columns={df.columns[0]: "Method"}
            )

            chart = df.melt(
                id_vars="Method",
                value_vars=[
                    "precision",
                    "recall",
                    "false_positive_rate",
                    "timely_detection_rate"
                ],
                var_name="Metric",
                value_name="Rate"
            )

            chart["Metric"] = (
                chart["Metric"]
                .str.replace("_", " ")
                .str.title()
            )

            fig = px.bar(
                chart,
                x="Metric",
                y="Rate",
                color="Method",
                barmode="group",
                color_discrete_sequence=[
                    "#64748B",
                    "#0D9488",
                    "#9333EA"
                ]
            )

            fig.update_yaxes(
                tickformat=".0%",
                range=[0, 1.08]
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            with st.expander("Complete benchmark data"):

                st.dataframe(
                    df,
                    hide_index=True,
                    use_container_width=True
                )

        path = DATA / "ml_scenario_comparison.csv"

        if path.exists():

            st.subheader("Scenario-specific alarm rates")

            df = pd.read_csv(path)

            df = df.set_index(df.columns[0])

            fig = px.imshow(
                df,
                text_auto=".0%",
                aspect="auto",
                color_continuous_scale=[
                    "#F1F5F9", "#0D9488"
                ],
                zmin=0,
                zmax=1
            )

            fig.update_layout(
                height=450
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        st.info(
            "Anomaly detectors identify unusual behavior, "
            "not necessarily biological fouling. "
            "Advanced scenarios reveal the limitations "
            "of causal diagnosis from two sensor signals."
        )

    with forecasting:

        st.subheader("Rolling-origin forecast evaluation")

        path = DATA / "adaptive_forecast_comparison.csv"

        if path.exists():

            df = pd.read_csv(path)

            for metric, title in [
                (
                    "flux_mae",
                    "Normalized flux prediction error"
                ),
                (
                    "pressure_mae",
                    "Pressure-drop prediction error"
                ),
                (
                    "threshold_mae_days",
                    "Matched threshold timing error"
                ),
                (
                    "threshold_recall",
                    "Upcoming threshold crossings detected"
                )
            ]:

                fig = px.bar(
                    df,
                    x="method",
                    y=metric,
                    title=title,
                    color="method",
                    text_auto=".3f",
                    color_discrete_sequence=[
                        "#0D9488",
                        "#2563EB",
                        "#94A3B8",
                        "#64748B"
                    ]
                )

                fig.update_layout(
                    showlegend=False,
                    height=340
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            st.caption(
                "Timing error includes successfully matched "
                "threshold predictions only. Recall must be "
                "considered alongside timing accuracy."
            )

            with st.expander("Full forecasting metrics"):

                st.dataframe(
                    df,
                    hide_index=True,
                    use_container_width=True
                )

        else:

            st.info(
                "Run src.evaluate_adaptive to generate "
                "the comparative forecasting results."
            )

    with economics:

        st.subheader("Default economic scenario")

        path = DATA / "cip_optimization_results.csv"

        if path.exists():

            df = pd.read_csv(path)

            baseline = df.loc[
                df["policy"] == "conventional"
            ].iloc[0]

            best = df.sort_values(
                "total_cost_usd"
            ).iloc[0]

            savings = (
                baseline["total_cost_usd"]
                - best["total_cost_usd"]
            )

            a, b, c = st.columns(3)

            a.metric(
                "Policies evaluated", len(df)
            )

            b.metric(
                "Modeled savings",
                f"${savings:,.0f}"
            )

            c.metric(
                "Economic loss reduction",
                f"{savings / baseline['total_cost_usd']:.2%}"
            )

            fig = px.scatter(
                df,
                x="actual_production_m3",
                y="total_cost_usd",
                color="policy",
                size="cleaning_events",
                hover_data=[
                    "fixed_interval",
                    "proactive_threshold",
                    "threshold_days"
                ],
                labels={
                    "actual_production_m3":
                        "Water produced (m³)",
                    "total_cost_usd":
                        "Economic loss (USD)"
                },
                title="Production-cost trade-off"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.caption(
                "Marker size represents cleaning frequency. "
                "Each point is a tested policy configuration."
            )

        st.warning(
            "Economic results use illustrative assumptions "
            "and idealized physical-state information. "
            "They do not demonstrate realized industrial "
            "savings from the detection algorithm."
        )
