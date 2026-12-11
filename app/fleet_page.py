"""Fleet monitoring interface."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


def render_fleet(fleet):

    day = st.slider(
        "Simulation operating day",
        0, 179, 30
    )

    current = fleet.loc[
        fleet["day"] == day
    ].copy()

    critical = current["conventional_alert"]
    warning = current["cusum_alert"] & ~critical
    normal = ~(critical | warning)

    a, b, c, d = st.columns(4)

    a.metric(
        "Average normalized flux",
        f"{current['normalized_flux'].mean():.1%}"
    )

    b.metric(
        "Normal units",
        int(normal.sum())
    )

    c.metric(
        "Early warnings",
        int(warning.sum())
    )

    d.metric(
        "Threshold exceeded",
        int(critical.sum())
    )

    st.caption(
        "20 simulated RO units | "
        f"Operating day {day} of 179"
    )

    st.subheader("Fleet performance")

    history = fleet.loc[
        fleet["day"] <= day
    ]

    signal = st.radio(
        "Performance indicator",
        ["Normalized flux", "Channel pressure drop"],
        horizontal=True
    )

    column = (
        "normalized_flux"
        if signal == "Normalized flux"
        else "relative_channel_dp"
    )

    threshold = (
        0.90 if column == "normalized_flux"
        else 1.15
    )

    show_all = st.toggle(
        "Show individual unit trajectories"
    )

    if show_all:

        fig = px.line(
            history,
            x="day",
            y=column,
            color="unit_id"
        )

    else:

        trend = history.groupby("day")[column].agg(
            average="mean",
            low=lambda x: x.quantile(0.10),
            high=lambda x: x.quantile(0.90)
        ).reset_index()

        fig = go.Figure()

        fig.add_scatter(
            x=trend["day"],
            y=trend["low"],
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip"
        )

        fig.add_scatter(
            x=trend["day"],
            y=trend["high"],
            fill="tonexty",
            fillcolor="rgba(13,148,136,0.15)",
            line=dict(width=0),
            name="Fleet 10th-90th percentile"
        )

        fig.add_scatter(
            x=trend["day"],
            y=trend["average"],
            line=dict(
                color="#0D9488",
                width=3
            ),
            name="Fleet mean"
        )

    fig.add_hline(
        y=threshold,
        line_color="#DC2626",
        line_dash="dash",
        annotation_text="Cleaning benchmark"
    )

    fig.update_layout(
        height=380,
        paper_bgcolor="white",
        plot_bgcolor="white",
        xaxis_title="Operating day",
        yaxis_title=signal,
        margin=dict(l=30, r=20, t=30, b=30),
        legend=dict(
            orientation="h",
            y=1.12
        ),
        font=dict(color="#102638")
    )

    fig.update_yaxes(
        tickformat=".0%",
        gridcolor="#E2E8F0"
    )

    fig.update_xaxes(
        gridcolor="#F1F5F9"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "The shaded region represents variation "
        "across fleet units, not forecast uncertainty."
    )

    st.subheader("Membrane health")

    a, b = st.columns([2, 1])

    selected = a.multiselect(
        "Filter by operating status",
        options=[
            "Normal",
            "Investigate",
            "Fouling-consistent anomaly",
            "Threshold exceeded"
        ]
    )

    sorting = b.selectbox(
        "Sort units by",
        ["Unit ID", "Lowest flux", "Highest pressure drop"]
    )

    visible = current.copy()

    if selected:
        visible = visible.loc[
            visible["operating_status"].isin(selected)
        ]

    if sorting == "Lowest flux":
        visible = visible.sort_values(
            "normalized_flux"
        )

    elif sorting == "Highest pressure drop":
        visible = visible.sort_values(
            "relative_channel_dp",
            ascending=False
        )

    else:
        visible = visible.sort_values("unit_id")

    colors = {
        "Normal": "#15803D",
        "Investigate": "#B45309",
        "Fouling-consistent anomaly": "#C2410C",
        "Threshold exceeded": "#B91C1C"
    }

    cols = st.columns(4)

    for i, (_, row) in enumerate(
        visible.iterrows()
    ):

        state = row["operating_status"]
        color = colors[state]

        with cols[i % 4]:

            st.html(f"""
            <div class="unit-card"
                 style="border-left:4px solid {color}">

                <div style="
                    display:flex;
                    justify-content:space-between;
                    align-items:center;
                ">
                    <span class="unit-id">
                        {row['unit_id']}
                    </span>
                    <span style="
                        color:{color};
                        font-size:15px;
                    ">●</span>
                </div>

                <div style="
                    color:{color};
                    font-size:11px;
                    margin-top:6px;
                    font-weight:600;
                ">
                    {state}
                </div>

                <div class="unit-value">
                    {row['normalized_flux']:.1%}
                </div>

                <div class="unit-label">
                    Normalized permeate flux
                </div>

                <div class="unit-secondary">
                    Channel DP:
                    {row['relative_channel_dp']:.1%}
                    of baseline
                </div>

            </div>
            """)

    st.subheader("Operating data")

    table = current[[
        "unit_id",
        "normalized_flux",
        "relative_channel_dp",
        "tmp_bar",
        "temperature_c",
        "operating_status"
    ]]

    st.dataframe(
        table,
        hide_index=True,
        use_container_width=True,
        column_config={
            "unit_id": "RO unit",
            "normalized_flux": st.column_config.NumberColumn(
                "Normalized flux (ratio)",
                format="%.3f"
            ),
            "relative_channel_dp": st.column_config.NumberColumn(
                "Relative channel DP",
                format="%.3f"
            ),
            "tmp_bar": st.column_config.NumberColumn(
                "TMP (bar)",
                format="%.2f"
            ),
            "temperature_c": st.column_config.NumberColumn(
                "Temperature (C)",
                format="%.1f"
            ),
            "operating_status": "Operating status"
        }
    )

    st.download_button(
        "Download operating snapshot",
        table.to_csv(index=False),
        file_name=f"fleet_day_{day}.csv",
        mime="text/csv"
    )
