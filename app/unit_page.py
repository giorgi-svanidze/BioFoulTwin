"""Interactive individual membrane analysis."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def sensor_chart(data, column, title, limit,
                 early=None, conventional=None):

    fig = go.Figure()

    fig.add_scatter(
        x=data["day"],
        y=data[column],
        mode="lines",
        name="Measured signal",
        line=dict(color="#0D9488", width=2.5),
        fill="tozeroy" if "cusum" in column else None,
        fillcolor="rgba(13,148,136,0.08)"
    )

    fig.add_hline(
        y=limit,
        line_dash="dash",
        line_color="#DC2626",
        annotation_text="Control limit"
    )

    if early is not None:
        fig.add_vline(
            x=int(early),
            line_color="#D97706",
            line_dash="dash"
        )

    if conventional is not None:
        fig.add_vline(
            x=int(conventional),
            line_color="#DC2626",
            line_dash="dot"
        )

    fig.update_layout(
        title=title,
        height=330,
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=35, r=20, t=55, b=35),
        font=dict(color="#102638"),
        showlegend=False,
        xaxis_title="Operating day"
    )

    fig.update_yaxes(gridcolor="#E2E8F0")
    fig.update_xaxes(gridcolor="#F1F5F9")

    if "cusum" not in column:
        fig.update_yaxes(tickformat=".0%")

    return fig


def first_alert(data, column):

    days = data.loc[data[column], "day"]

    return (
        int(days.min())
        if not days.empty else None
    )


def render_unit(fleet):

    a, b = st.columns(2)

    unit = a.selectbox(
        "Membrane unit",
        sorted(fleet["unit_id"].unique())
    )

    day = b.slider(
        "Observation day",
        0, 179, 30
    )

    history = fleet.loc[
        (fleet["unit_id"] == unit)
        & (fleet["day"] <= day)
    ].sort_values("day")

    latest = history.iloc[-1]

    early = first_alert(
        history, "cusum_alert"
    )

    conventional = first_alert(
        history, "conventional_alert"
    )

    state = latest["operating_status"]

    colors = {
        "Normal": "#15803D",
        "Investigate": "#B45309",
        "Fouling-consistent anomaly": "#C2410C",
        "Threshold exceeded": "#B91C1C"
    }

    color = colors[state]

    st.html(f"""
<div style="background:white;
border:1px solid #E2E8F0;
border-left:5px solid {color};
border-radius:10px;
padding:20px;
margin:8px 0 18px;">
<div style="color:#64748B;
font-size:11px;letter-spacing:1px;">
MEMBRANE OPERATING PROFILE
</div>
<h2 style="margin:8px 0;">{unit}</h2>
<div style="color:{color};font-weight:600;">
{state}
</div>
<div style="color:#64748B;font-size:13px;">
Simulation day {day} · Historical observations only
</div>
</div>
    """)

    a, b, c, d = st.columns(4)

    a.metric(
        "Normalized flux",
        f"{latest['normalized_flux']:.1%}"
    )

    b.metric(
        "Relative channel DP",
        f"{latest['relative_channel_dp']:.1%}"
    )

    c.metric(
        "Transmembrane pressure",
        f"{latest['tmp_bar']:.2f} bar"
    )

    d.metric(
        "Feed temperature",
        f"{latest['temperature_c']:.1f} °C"
    )

    st.subheader("Detection timeline")

    a, b, c = st.columns(3)

    a.metric(
        "First CUSUM warning",
        f"Day {early}"
        if early is not None else "None"
    )

    b.metric(
        "First benchmark crossing",
        f"Day {conventional}"
        if conventional is not None
        else "Not observed"
    )

    lead = (
        conventional - early
        if conventional is not None
        and early is not None
        else None
    )

    c.metric(
        "Observed warning lead time",
        f"{lead} days"
        if lead is not None
        else "Not established"
    )

    performance, statistics, records = st.tabs([
        "Membrane performance",
        "Statistical monitoring",
        "Operating records"
    ])

    with performance:

        a, b = st.columns(2)

        a.plotly_chart(
            sensor_chart(
                history,
                "normalized_flux",
                "Normalized permeate flux",
                0.90,
                early,
                conventional
            ),
            use_container_width=True
        )

        b.plotly_chart(
            sensor_chart(
                history,
                "relative_channel_dp",
                "Relative channel pressure drop",
                1.15,
                early,
                conventional
            ),
            use_container_width=True
        )

        st.caption(
            "Orange: first CUSUM alert. "
            "Red vertical line: first conventional "
            "benchmark crossing."
        )

    with statistics:

        zoom = st.checkbox(
            "Focus on initial detection period"
        )

        displayed = history

        if zoom and early is not None:

            displayed = history.loc[
                history["day"] <= early + 10
            ]

        a, b = st.columns(2)

        a.plotly_chart(
            sensor_chart(
                displayed,
                "flux_cusum",
                "Flux CUSUM",
                0.10,
                early,
                conventional
            ),
            use_container_width=True
        )

        b.plotly_chart(
            sensor_chart(
                displayed,
                "pressure_cusum",
                "Pressure-drop CUSUM",
                0.20,
                early,
                conventional
            ),
            use_container_width=True
        )

    with records:

        observable = history[[
            "day",
            "flux_lmh",
            "normalized_flux",
            "tmp_bar",
            "relative_channel_dp",
            "temperature_c",
            "operating_status"
        ]]

        st.dataframe(
            observable,
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "Export unit operating history",
            observable.to_csv(index=False),
            f"{unit}_day_{day}.csv",
            "text/csv"
        )

    st.subheader("Diagnostic assessment")

    if latest["conventional_alert"]:

        st.error(
            "Conventional performance benchmark exceeded. "
            "Review operating conditions and cleaning "
            "requirements. The cause is not established."
        )

    elif latest["suspected_biofouling"]:

        st.warning(
            "Both sensor channels indicate deterioration. "
            "Biofouling, scaling, channel blockage and "
            "correlated sensor errors remain possible."
        )

    elif latest["cusum_alert"]:

        st.warning(
            "A statistical deviation has been detected. "
            "Investigate instrumentation and operating "
            "conditions before taking corrective action."
        )

    else:

        st.success(
            "No monitored control limit is currently exceeded."
        )

    with st.expander("Suggested diagnostic checks"):

        st.markdown("""
- Verify pressure and flow sensor calibration.
- Review feed temperature, flow and conductivity.
- Examine mineral scaling potential.
- Review cleaning history and membrane condition.
- Consider biological measurements such as ATP.
        """)

    st.caption(
        "Research simulation only. Diagnostic outputs "
        "are not confirmed identifications of fouling."
    )
