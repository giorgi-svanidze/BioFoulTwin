"""BioFoulTwin visual design system."""

import streamlit as st


def apply_styles():

    st.html("""
    <style>

    :root {
        --navy: #102638;
        --teal: #0D9488;
        --border: #E2E8F0;
        --muted: #64748B;
    }

    .stApp {
        background: #F5F7FA;
    }

    .block-container {
        max-width: 1600px;
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    h1, h2, h3 {
        color: #102638;
        letter-spacing: -0.035em;
    }

    h1 {
        font-size: 2.2rem;
        font-weight: 750;
    }

    h2 {
        font-size: 1.35rem;
        font-weight: 650;
    }

    [data-testid="stSidebar"] {
        background: #102638;
        border-right: 1px solid #243F51;
    }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #D5E2EC;
    }

    [data-testid="stSidebar"] hr {
        border-color: #30495B;
    }

    [data-testid="stSidebar"] [role="radiogroup"] {
        gap: 5px;
    }

    [data-testid="stSidebar"] [role="radiogroup"] label {
        padding: 10px 12px;
        border-radius: 7px;
        width: 100%;
    }

    [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background: #1D3D50;
    }

    [data-testid="stSidebar"] label:has(input:checked) {
        background: #1C4655;
    }

    [data-testid="stMetric"] {
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 16px 18px;
        box-shadow: 0 2px 4px rgba(15,35,49,0.03);
    }

    [data-testid="stMetricValue"] {
        color: #102638;
        font-weight: 700;
        letter-spacing: -0.04em;
    }

    [data-testid="stMetricLabel"] {
        color: #64748B;
    }

    [data-testid="stPlotlyChart"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 8px;
    }

    .bio-brand {
        padding: 0 0 20px;
    }

    .bio-brand-title {
        color: #FFFFFF;
        font-size: 26px;
        font-weight: 750;
        letter-spacing: -1px;
    }

    .bio-brand-subtitle {
        color: #9BB5C5;
        font-size: 10px;
        letter-spacing: 1.2px;
        margin-top: 8px;
    }

    .bio-mode {
        background: #173D47;
        border: 1px solid #28616A;
        color: #A7F3D0;
        border-radius: 7px;
        padding: 10px;
        font-size: 11px;
        margin-top: 18px;
    }

    .bio-disclaimer {
        background: #193548;
        border: 1px solid #30495B;
        color: #C1D1DD;
        font-size: 12px;
        line-height: 1.6;
        padding: 13px;
        border-radius: 8px;
    }

    .bio-eyebrow {
        color: #0D9488;
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 1.7px;
        text-transform: uppercase;
    }

    .bio-hero {
        background: linear-gradient(
            115deg, #102638, #164956
        );
        border-radius: 14px;
        padding: 38px;
        color: white;
        margin-bottom: 24px;
    }

    .bio-hero h1 {
        color: white;
        font-size: 38px;
        margin-bottom: 12px;
    }

    .bio-hero p {
        color: #C5DDE5;
        font-size: 16px;
        line-height: 1.7;
        max-width: 800px;
    }

    .unit-card {
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 9px;
        padding: 14px;
        margin-bottom: 12px;
        min-height: 145px;
    }

    .unit-id {
        color: #102638;
        font-weight: 700;
        font-size: 14px;
    }

    .unit-value {
        color: #102638;
        font-weight: 650;
        font-size: 25px;
        letter-spacing: -1px;
        margin-top: 10px;
    }

    .unit-label {
        color: #64748B;
        font-size: 11px;
    }

    .unit-secondary {
        color: #64748B;
        font-size: 12px;
        margin-top: 8px;
    }

    .stButton > button,
    .stDownloadButton > button {
        border-radius: 7px;
        font-weight: 600;
    }

    </style>
    """)


def sidebar_brand():

    from pathlib import Path

    logo = (
        Path(__file__).resolve().parents[1]
        / "assets" / "logo.svg"
    )

    st.sidebar.image(str(logo), width=55)


    st.sidebar.html("""
    <div class="bio-brand">
        <div class="bio-brand-title">
            BioFoulTwin
        </div>
        <div class="bio-brand-subtitle">
            MEMBRANE INTELLIGENCE PLATFORM
        </div>
        <div class="bio-mode">
            ● SIMULATION WORKSPACE
        </div>
    </div>
    """)
