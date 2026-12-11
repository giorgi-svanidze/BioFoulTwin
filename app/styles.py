"""Visual design system for BioFoulTwin."""

import streamlit as st


def apply_styles():

    st.markdown("""
    <style>

    .stApp {
        background-color: #F1F5F9;
    }

    .block-container {
        max-width: 1600px;
        padding-top: 2.5rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3 {
        color: #102331;
        letter-spacing: -0.025em;
    }

    h1 {
        font-weight: 750;
    }

    [data-testid="stSidebar"] {
        background-color: #102B3C;
        border-right: 1px solid #244454;
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label {
        color: #DCE8EF;
    }

    [data-testid="stSidebar"] hr {
        border-color: #345161;
    }

    [data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #DCE5EC;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 2px 5px rgba(15, 35, 49, 0.04);
    }

    [data-testid="stMetricValue"] {
        color: #102331;
        font-weight: 700;
        letter-spacing: -0.04em;
    }

    [data-testid="stMetricLabel"] {
        color: #64748B;
    }

    [data-testid="stPlotlyChart"] {
        background-color: #FFFFFF;
        border: 1px solid #DCE5EC;
        border-radius: 12px;
        padding: 12px;
    }

    [data-testid="stDataFrame"] {
        border-radius: 10px;
        overflow: hidden;
    }

    .stButton > button,
    .stDownloadButton > button {
        border-radius: 8px;
        font-weight: 600;
    }

    .bio-brand {
        padding: 4px 0 24px 0;
    }

    .bio-brand-title {
        color: #FFFFFF;
        font-size: 27px;
        font-weight: 750;
        letter-spacing: -1px;
    }

    .bio-brand-subtitle {
        color: #9BB5C5;
        font-size: 10px;
        letter-spacing: 1.4px;
        margin-top: 5px;
    }

    .bio-mode {
        background: #163D47;
        border: 1px solid #28616A;
        border-radius: 8px;
        padding: 12px;
        color: #A7F3D0;
        font-size: 12px;
        margin-top: 15px;
    }

    .bio-eyebrow {
        color: #0D9488;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1.8px;
        text-transform: uppercase;
    }

    </style>
    """, unsafe_allow_html=True)


def sidebar_brand():

    st.sidebar.markdown("""
    <div class="bio-brand">
        <div class="bio-brand-title">BioFoulTwin</div>
        <div class="bio-brand-subtitle">
            MEMBRANE OPERATIONS INTELLIGENCE
        </div>
        <div class="bio-mode">
            ● SIMULATION MODE
        </div>
    </div>
    """, unsafe_allow_html=True)

