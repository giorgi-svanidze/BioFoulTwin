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

from app.unit_page import render_unit
from app.prediction_page import render_prediction
from app.research_page import render_research

from app.home import render_home
from app.fleet_page import render_fleet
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

page = st.sidebar.radio(
    "Workspace",
    [
        "Project Home",
        "Fleet Overview",
        "Unit Analysis",
        "Predictive Twin",
        "CIP Optimizer",
        "Model Evaluation",
        "Methodology"
    ],
    label_visibility="collapsed"
)

st.sidebar.divider()

st.sidebar.markdown("""
<div class="bio-disclaimer">
    <strong>Research prototype</strong><br>
    Synthetic operating data only.
    Not connected to a real industrial plant.
</div>
""", unsafe_allow_html=True)

st.sidebar.caption(
    "Giorgi Svanidze | BioFoulTwin v0.3"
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

if page == "Project Home":

    render_home()

elif page == "Fleet Overview":

    render_fleet(fleet)


elif page == "Unit Analysis":

    render_unit(fleet)


elif page == "Predictive Twin":

    render_prediction(fleet)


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

    render_research()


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

