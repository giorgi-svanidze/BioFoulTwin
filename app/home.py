"""Project landing page."""

import streamlit as st


def render_home():

    st.html("""
    <div class="bio-hero">
        <div style="
            color:#5EEAD4;
            font-size:11px;
            letter-spacing:2px;
            font-weight:700;
        ">
            COMPUTATIONAL ENGINEERING RESEARCH
        </div>

        <h1>Intelligent membrane monitoring.</h1>

        <p>
        BioFoulTwin integrates biological growth
        kinetics, membrane transport modeling,
        statistical process control and predictive
        analytics to explore reverse osmosis
        fouling and cleaning optimization.
        </p>

        <div style="
            font-size:12px;
            color:#9CC5CB;
            margin-top:20px;
        ">
        RESEARCH PROTOTYPE · SYNTHETIC DATA
        </div>
    </div>
    """)

    a, b, c, d = st.columns(4)

    a.metric("Virtual RO units", "20")
    b.metric("Synthetic stress-test cases", "900")
    c.metric("Forecasts evaluated", "560")
    d.metric("Cleaning policies tested", "101")

    st.subheader(
        "From biological mechanisms to operational decisions"
    )

    a, b, c = st.columns(3)

    with a:
        st.markdown("### 01 / Monitor")
        st.write(
            "Detect sustained deterioration using "
            "dual-signal CUSUM and multivariable "
            "anomaly analysis."
        )

    with b:
        st.markdown("### 02 / Predict")
        st.write(
            "Fit mechanistic models to historical "
            "measurements and forecast future "
            "membrane performance."
        )

    with c:
        st.markdown("### 03 / Optimize")
        st.write(
            "Compare membrane cleaning policies "
            "under adjustable operating and "
            "economic assumptions."
        )

    st.divider()

    st.subheader("Computational research findings")

    a, b, c = st.columns(3)

    a.metric(
        "Median CUSUM lead time",
        "10 days"
    )

    b.metric(
        "Adaptive threshold timing MAE",
        "3.58 days"
    )

    c.metric(
        "Modeled CIP cost reduction",
        "6.83%"
    )

    st.caption(
        "Results refer to separate synthetic evaluation "
        "experiments. Timing MAE is calculated for "
        "successfully matched threshold events. "
        "Economic savings use illustrative assumptions."
    )

    st.subheader("What the research revealed")

    st.write(
        "Advanced stress testing demonstrated that "
        "biofouling, mineral scaling, feed-channel "
        "blockage and correlated sensor drift can "
        "produce similar operational signatures."
    )

    st.write(
        "BioFoulTwin therefore separates anomaly "
        "detection from causal diagnosis and reports "
        "the limitations of its predictive models."
    )

    st.warning(
        "All plant data are synthetic. This platform "
        "has not been experimentally validated and "
        "is not intended for industrial process control."
    )

    st.divider()

    st.markdown("### About the developer")

    st.write(
        "Giorgi Svanidze | Chemical and Biomolecular "
        "Engineering | Case Western Reserve University"
    )

    st.markdown(
        "[Explore the source code on GitHub]"
        "(https://github.com/"
        "giorgi-svanidze/BioFoulTwin)"
    )
