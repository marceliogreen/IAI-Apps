from __future__ import annotations

import streamlit as st


IVORY = "#F2EFE6"
INK = "#1C2B2E"
SLATE = "#2D3E42"
TEAL = "#0F5C63"
GOLD = "#C49A3E"
TEAL_SOFT = "#D9E6E4"
GOLD_SOFT = "#EEE3CA"
STONE = "#8A847A"

HEADER_FONT = "Georgia, 'Times New Roman', serif"
BODY_FONT = "Arial, Helvetica, sans-serif"
MONO_FONT = "'Courier New', Courier, monospace"


def inject_css(streamlit_module=st) -> None:
    streamlit_module.markdown(
        f"""
        <style>
        html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
            background: {IVORY};
            color: {INK};
            font-family: {BODY_FONT};
        }}

        [data-testid="stHeader"] {{
            background: rgba(0, 0, 0, 0);
        }}

        .main .block-container {{
            padding-top: 1.2rem;
            padding-bottom: 2rem;
            max-width: 1320px;
        }}

        h1, h2, h3, h4, h5, h6, .studio-header {{
            font-family: {HEADER_FONT};
            color: {INK};
            letter-spacing: 0.01em;
        }}

        p, li, div, span, label {{
            font-family: {BODY_FONT};
        }}

        code, pre, .mono-label {{
            font-family: {MONO_FONT};
        }}

        .studio-topbar {{
            background: linear-gradient(135deg, {TEAL} 0%, {SLATE} 100%);
            border: 1px solid rgba(28, 43, 46, 0.08);
            border-radius: 22px;
            padding: 1.15rem 1.4rem;
            box-shadow: 0 10px 28px rgba(28, 43, 46, 0.10);
            margin-bottom: 1rem;
        }}

        .studio-topbar h1, .studio-topbar p {{
            color: {IVORY};
            margin: 0;
        }}

        .studio-subtitle {{
            color: rgba(242, 239, 230, 0.88);
            font-size: 0.96rem;
            margin-top: 0.18rem;
        }}

        .studio-card {{
            background: rgba(255, 255, 255, 0.42);
            border: 1px solid rgba(45, 62, 66, 0.10);
            border-radius: 20px;
            padding: 1rem 1rem 0.85rem 1rem;
            box-shadow: 0 8px 22px rgba(28, 43, 46, 0.06);
        }}

        .studio-card-title {{
            font-family: {HEADER_FONT};
            font-size: 1.05rem;
            color: {INK};
            margin-bottom: 0.5rem;
        }}

        .stButton > button {{
            border-radius: 999px;
            border: 1px solid {TEAL};
            background: {TEAL};
            color: {IVORY};
            font-family: {BODY_FONT};
            font-weight: 700;
            padding: 0.6rem 1rem;
        }}

        .stButton > button:hover {{
            border-color: {GOLD};
            background: {GOLD};
            color: {INK};
        }}

        .stRadio label, .stSlider label, .stSelectbox label {{
            color: {INK};
            font-weight: 600;
        }}

        .stSlider [data-baseweb="slider"] div[role="slider"] {{
            background: {GOLD};
            border-color: {GOLD};
        }}

        .stSlider [data-baseweb="slider"] [data-testid="stTickBar"] {{
            color: {STONE};
        }}

        [data-testid="stMetric"] {{
            background: rgba(255, 255, 255, 0.55);
            border-radius: 18px;
            padding: 0.6rem 0.9rem;
            border: 1px solid rgba(28, 43, 46, 0.08);
        }}

        [data-testid="stExpander"] {{
            border: 1px solid rgba(28, 43, 46, 0.12);
            border-radius: 18px;
            background: rgba(255, 255, 255, 0.33);
        }}

        .narration-entry {{
            border-left: 5px solid {TEAL};
            background: rgba(255, 255, 255, 0.56);
            border-radius: 14px;
            padding: 0.75rem 0.9rem;
            margin-bottom: 0.6rem;
        }}

        .narration-entry.agent {{
            border-left-color: {GOLD};
        }}

        .narration-entry.sim {{
            border-left-color: {STONE};
        }}

        .narration-ts {{
            color: {STONE};
            font-size: 0.82rem;
            margin-bottom: 0.2rem;
            font-family: {MONO_FONT};
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
