"""BioFoulTwin interactive decision-support prototype."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from app.styles import apply_styles, sidebar_brand

from src.diagnostics import diagnose
from src.digital_twin import forecast_unit
from src.adaptive_twin import adaptive_forecast
from src.cost_model import optimize_cleaning
from src.cip_model import simulate_cleaning


st.set_page_config(
    page_title="BioFoulTwin",
    page_icon="🌊",
    layout="wide"
)

apply_styles()

DATA = ROOT / "data"


@st.cache_data
def load_csv(filename):
    return pd.read_csv(DATA / filename)


@st.cache_data
def load_fleet():
    df = load_csv("synthetic_ro_fleet.csv")
    return diagnose(df)


def money(value):
    return f"${value:,.2f}"


def status(row):

    if row["conventional_alert"]:
        return "Threshold exceeded"

    if row["suspected_biofouling"]:
        return "Fouling-consistent anomaly"

    if row["cusum_alert"]:
        return "Investigate"

    return "Normal"


fleet = load_fleet()

fleet["operating_status"] = fleet.apply(
    status, axis=1
)

sidebar_brand()

st.sidebar.caption(
    "RO membrane operations intelligence"
)

page = st.sidebar.selectbox(
    "Navigation",
    [
        "Fleet Overview",
        "Unit Analysis",
        "Predictive Twin",
        "CIP Optimizer",
        "Model Evaluation",
        "Methodology"
    ]
)

st.sidebar.divider()

st.sidebar.info(
    "SIMULATION MODE\n\n"
    "All operating data are synthetic. "
    "Not connected to a real industrial plant."
)

st.sidebar.caption(
    "Developed by Giorgi Svanidze"
)

st.markdown(
    '<div class="bio-eyebrow">BIOFOULTWIN / WORKSPACE</div>',
    unsafe_allow_html=True
)

st.title(page)

st.caption(
    "BioFoulTwin | Physics-informed RO membrane "
    "monitoring and decision support"
)


# ------------------------------------------
# PAGE 1: FLEET OVERVIEW
# ------------------------------------------

if page == "Fleet Overview":

    day = st.slider(
        "Operating day",
        0, 179, 30
    )

    current = fleet[
        fleet["day"] == day
    ].copy()

    a, b, c, d = st.columns(4)

    a.metric(
        "RO units",
        current["unit_id"].nunique()
    )

    b.metric(
        "Average normalized flux",
        f"{current['normalized_flux'].mean():.1%}"
    )

    c.metric(
        "Units requiring investigation",
        int(current["cusum_alert"].sum())
    )

    d.metric(
        "Conventional threshold exceeded",
        int(current["conventional_alert"].sum())
    )

    st.subheader("Fleet status")

    colors = {
        "Normal": "#15803D",
        "Investigate": "#B45309",
        "Fouling-consistent anomaly": "#C2410C",
        "Threshold exceeded": "#B91C1C"
    }

    cols = st.columns(5)

    for i, (_, row) in enumerate(
        current.iterrows()
    ):

        with cols[i % 5]:

            state = row["operating_status"]
            color = colors[state]

            st.markdown(
                f"""
                <div style="
                    border:1px solid #CBD5E1;
                    border-left:5px solid {color};
                    border-radius:8px;
                    padding:12px;
                    margin-bottom:12px;
                    background:white;
                ">
                <strong style="color:#102331">
                {row['unit_id']}
                </strong><br>
                <span style="
                    color:{color};
                    font-size:12px;
                ">{state}</span><br>
                <span style="
                    color:#102331;
                    font-size:20px;
                ">
                {row['normalized_flux']:.1%}
                </span>
                </div>
                """,
                unsafe_allow_html=True
            )

    history = fleet[
        fleet["day"] <= day
    ]

    st.subheader("Fleet performance history")

    fig = px.line(
        history,
        x="day",
        y="normalized_flux",
        color="unit_id",
        labels={
            "day": "Operating day",
            "normalized_flux": "Normalized flux"
        }
    )

    fig.add_hline(
        y=0.90,
        line_dash="dash",
        line_color="red"
    )

    fig.update_layout(
        legend_title="RO unit"
    )

    st.plotly_chart(
        fig, use_container_width=True
    )

    st.subheader("Unit operating records")

    st.dataframe(
        current[[
            "unit_id",
            "normalized_flux",
            "relative_channel_dp",
            "temperature_c",
            "operating_status"
        ]],
        use_container_width=True,
        hide_index=True
    )


# ------------------------------------------
# PAGE 2: UNIT ANALYSIS
# ------------------------------------------

elif page == "Unit Analysis":

    unit = st.selectbox(
        "Select RO unit",
        sorted(fleet["unit_id"].unique())
    )

    group = fleet[
        fleet["unit_id"] == unit
    ].sort_values("day")

    early = group.loc[
        group["cusum_alert"], "day"
    ]

    conventional = group.loc[
        group["conventional_alert"], "day"
    ]

    early_day = (
        early.min()
        if not early.empty else None
    )

    conventional_day = (
        conventional.min()
        if not conventional.empty else None
    )

    a, b, c = st.columns(3)

    a.metric(
        "CUSUM alert day",
        early_day if early_day is not None
        else "None"
    )

    b.metric(
        "Conventional alert day",
        conventional_day
        if conventional_day is not None
        else "None"
    )

    lead = (
        conventional_day - early_day
        if early_day is not None
        and conventional_day is not None
        else None
    )

    c.metric(
        "Detection lead time",
        f"{lead} days"
        if lead is not None else "Unknown"
    )

    signals = [
        ("normalized_flux", "Normalized flux", 0.90),
        ("relative_channel_dp",
         "Relative channel pressure drop", 1.15),
        ("flux_cusum", "Flux CUSUM", 0.10),
        ("pressure_cusum", "Pressure CUSUM", 0.20)
    ]

    for column, title, limit in signals:

        fig = px.line(
            group,
            x="day",
            y=column,
            title=title
        )

        fig.add_hline(
            y=limit,
            line_dash="dash",
            line_color="red"
        )

        if early_day is not None:

            fig.add_vline(
                x=int(early_day),
                line_color="orange",
                line_dash="dash"
            )

        if conventional_day is not None:

            fig.add_vline(
                x=int(conventional_day),
                line_color="red",
                line_dash="dot"
            )

        fig.update_layout(height=320)

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.warning(
        "Sensor deterioration does not uniquely "
        "identify biofouling. Scaling, blockage "
        "and sensor faults can produce similar signals."
    )


# ------------------------------------------
# PAGE 3: PREDICTIVE TWIN
# ------------------------------------------

elif page == "Predictive Twin":

    unit = st.selectbox(
        "RO unit",
        sorted(fleet["unit_id"].unique())
    )

    model = st.radio(
        "Forecasting model",
        ["Original Twin", "Adaptive Twin"],
        horizontal=True
    )

    day = st.slider(
        "Forecast origin",
        10, 149, 20
    )

    horizon = st.slider(
        "Forecast horizon (days)",
        7, 30, 30
    )

    group = fleet[
        fleet["unit_id"] == unit
    ]

    try:

        if model == "Adaptive Twin":

            history, forecast, info = adaptive_forecast(
                group,
                current_day=day,
                horizon=horizon
            )

        else:

            history, forecast, info = forecast_unit(
                group,
                current_day=day,
                horizon=horizon
            )

        prediction = info["predicted_threshold_day"]

        if pd.notna(prediction):

            st.metric(
                "Predicted threshold crossing",
                f"Day {int(prediction)}",
                f"{int(prediction - day)} days from origin",
                delta_color="off"
            )

        else:

            st.info(
                "No threshold crossing predicted "
                "within the forecast horizon."
            )

        held_out = group[
            (group["day"] > day)
            & (group["day"] <= day + horizon)
        ]

        reveal = st.checkbox(
            "Show held-out simulated observations",
            value=True
        )

        signals = [
            ("normalized_flux", 0.90),
            ("relative_channel_dp", 1.15)
        ]

        for column, limit in signals:

            fig = go.Figure()

            fig.add_scatter(
                x=history["day"],
                y=history[column],
                name="Observed history",
                line=dict(color="#2563EB")
            )

            fig.add_scatter(
                x=forecast["day"],
                y=forecast[column],
                name="Model forecast",
                line=dict(
                    color="#0D9488",
                    dash="dash"
                )
            )

            if reveal:

                fig.add_scatter(
                    x=held_out["day"],
                    y=held_out[column],
                    name="Held-out observations",
                    line=dict(color="#94A3B8")
                )

            fig.add_hline(
                y=limit,
                line_dash="dot",
                line_color="red"
            )

            fig.add_vline(
                x=day,
                line_dash="dash"
            )

            fig.update_layout(
                title=column.replace("_", " ").title(),
                xaxis_title="Operating day"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with st.expander("Fitted model parameters"):
            st.json({
                key: (
                    float(value)
                    if pd.notna(value) else None
                )
                for key, value in info.items()
            })

    except (ValueError, RuntimeError) as error:

        st.error(
            f"Forecast unavailable: {error}"
        )

    st.warning(
        "Experimental conditional forecasts. "
        "Uncertainty intervals are not yet calibrated. "
        "Do not use for actual industrial cleaning decisions."
    )


# ------------------------------------------
# PAGE 4: CIP OPTIMIZER
# ------------------------------------------

elif page == "CIP Optimizer":

    st.subheader("Operating assumptions")

    a, b, c = st.columns(3)

    area = a.number_input(
        "Membrane area (m²)",
        min_value=100,
        max_value=100000,
        value=1000,
        step=100
    )

    cip_cost = b.number_input(
        "Direct cost per CIP ($)",
        min_value=0.0,
        value=1500.0,
        step=100.0
    )

    water_value = c.number_input(
        "Water production value ($/m³)",
        min_value=0.0,
        value=1.50,
        step=0.25
    )

    downtime = st.slider(
        "Cleaning downtime (hours)",
        0, 24, 6
    )

    efficiency = st.slider(
        "Biomass removal efficiency (%)",
        50, 99, 95
    )

    @st.cache_data
    def run_optimizer(
        area, cip_cost, water_value,
        efficiency, downtime
    ):

        return optimize_cleaning(
            area_m2=area,
            cip_cost=cip_cost,
            water_value=water_value,
            cleaning_efficiency=efficiency / 100,
            downtime_hours=downtime
        )

    results = run_optimizer(
        area, cip_cost, water_value,
        efficiency, downtime
    )

    screened = results[
        results["threshold_days"] == 0
    ]

    enforce = st.checkbox(
        "Require no benchmark crossings at daily checks",
        value=True
    )

    eligible = screened if enforce else results

    if eligible.empty:

        st.warning(
            "No tested policy satisfies "
            "the selected constraint."
        )

    else:

        best = eligible.iloc[0]

        baseline = results.loc[
            results["policy"] == "conventional"
        ].iloc[0]

        a, b, c = st.columns(3)

        a.metric(
            "Lowest modeled economic loss",
            money(best["total_cost_usd"])
        )

        b.metric(
            "Savings vs conventional",
            money(best["savings_vs_conventional"])
        )

        c.metric(
            "Cleaning events",
            int(best["cleaning_events"])
        )

        if best["policy"] == "proactive":

            st.subheader(
                f"Proactive cleaning at "
                f"{best['proactive_threshold']:.1%} "
                "normalized flux"
            )

        elif best["policy"] == "fixed":

            st.subheader(
                f"Fixed cleaning every "
                f"{int(best['fixed_interval'])} days"
            )

        else:

            st.subheader(
                "Conventional cleaning policy"
            )

        cost_comparison = pd.DataFrame({
            "Policy": ["Conventional", "Selected"],
            "Direct cleaning cost": [
                baseline["cleaning_cost_usd"],
                best["cleaning_cost_usd"]
            ],
            "Lost production value": [
                baseline["production_loss_usd"],
                best["production_loss_usd"]
            ]
        })

        fig = px.bar(
            cost_comparison,
            x="Policy",
            y=[
                "Direct cleaning cost",
                "Lost production value"
            ],
            barmode="stack",
            title="Economic loss comparison"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        selected_simulation = simulate_cleaning(
            policy=best["policy"],
            fixed_interval=(
                int(best["fixed_interval"])
                if pd.notna(best["fixed_interval"])
                else 30
            ),
            proactive_threshold=(
                float(best["proactive_threshold"])
                if pd.notna(best["proactive_threshold"])
                else 0.95
            ),
            cleaning_efficiency=efficiency / 100,
            downtime_hours=downtime
        )

        fig = px.line(
            selected_simulation,
            x="day",
            y="normalized_flux",
            title="Selected cleaning policy simulation"
        )

        fig.add_hline(
            y=0.90,
            line_dash="dash",
            line_color="red"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.subheader("All 101 tested policies")

    st.dataframe(
        results,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download optimization results",
        results.to_csv(index=False),
        "cip_optimization_results.csv",
        "text/csv"
    )

    st.caption(
        "Costs are illustrative. Energy, irreversible "
        "fouling, replacement and membrane degradation "
        "are excluded. The optimizer uses idealized "
        "physical states, not imperfect forecasts."
    )


# ------------------------------------------
# PAGE 5: MODEL EVALUATION
# ------------------------------------------

elif page == "Model Evaluation":

    st.subheader("Anomaly detection benchmark")

    files = [
        (
            "ml_model_comparison.csv",
            "Detection performance"
        ),
        (
            "ml_scenario_comparison.csv",
            "Alarm rates by scenario"
        ),
        (
            "adaptive_forecast_comparison.csv",
            "Forecasting performance"
        )
    ]

    for filename, title in files:

        st.markdown(f"### {title}")

        if (DATA / filename).exists():

            results = load_csv(filename)

            st.dataframe(
                results,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                f"Generate {filename} "
                "using the evaluation scripts."
            )

    st.warning(
        "All evaluations are synthetic. "
        "Anomaly detection and biofouling-specific "
        "classification are different objectives."
    )


# ------------------------------------------
# PAGE 6: METHODOLOGY
# ------------------------------------------

elif page == "Methodology":

    st.subheader("Biological growth kinetics")

    st.latex(
        r"\frac{dX}{dt}="
        r"\mu X(1-X/X_{max})-bX"
    )

    st.write(
        "Dimensionless logistic biofilm accumulation "
        "with a biomass decay term."
    )

    st.subheader("Membrane performance")

    st.latex(
        r"NF=\frac{1}{1+\alpha X}"
    )

    st.latex(
        r"DP_{relative}=1+\beta X"
    )

    st.subheader("Statistical process control")

    st.latex(
        r"C_t=\max(0,C_{t-1}+\mu_0-x_t-k)"
    )

    st.write(
        "One-sided cumulative sum detection "
        "identifies sustained sensor deviations."
    )

    st.subheader("Cleaning and economics")

    st.latex(
        r"X_{after}=(1-\eta)X_{before}"
    )

    st.latex(
        r"C_{total}=N_{CIP}c_{CIP}"
        r"+(V_{ideal}-V_{actual})c_{water}"
    )

    st.subheader("Scientific limitations")

    st.markdown("""
- Synthetic operating data only.
- Illustrative physical and biological parameters.
- No experimental calibration yet.
- Fouling mechanisms are not uniquely identifiable
  from flux and pressure measurements.
- Forecast uncertainty is not calibrated.
- Economic results depend on user assumptions.
- Not intended for actual industrial process control.
    """)

    st.subheader("Developer")

    st.write(
        "Giorgi Svanidze — Chemical and "
        "Biomolecular Engineering, "
        "Case Western Reserve University."
    )

    st.markdown(
        "[GitHub repository]"
        "(https://github.com/"
        "giorgi-svanidze/BioFoulTwin)"
    )

st.divider()

st.caption(
    "BioFoulTwin | Computational engineering "
    "research prototype | Synthetic data"
)

