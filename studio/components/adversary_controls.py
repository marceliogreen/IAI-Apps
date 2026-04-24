from __future__ import annotations

from typing import Dict, List

import numpy as np
import streamlit as st

from studio import state
from studio.theme import GOLD, IVORY, SLATE, TEAL


ORDER = [
    ("interference_sources", "Interference sources", 0, 5, 0),
    ("burst_probability", "Burst probability", 0.0, 0.8, 0.0),
    ("interference_power_dbm", "Interference power (dBm)", 0.0, 20.0, 0.0),
    ("kp_index", "Kp index", 0.0, 9.0, 0.0),
    ("uav_altitude", "UAV altitude (m)", 20.0, 200.0, 20.0),
    ("uav_drift", "UAV drift (m)", 0.0, 30.0, 0.0),
    ("surface_reflectivity", "Surface reflectivity", 0.1, 0.95, 0.45),
    ("occlusion_density", "Occlusion density", 0.0, 0.9, 0.0),
]


def _preset_to_state(name: str) -> None:
    state.apply_preset(name)


def _render_header() -> None:
    st.markdown('<div class="studio-card"><div class="studio-card-title">Adversary controls</div>', unsafe_allow_html=True)


def _render_footer() -> None:
    st.markdown("</div>", unsafe_allow_html=True)


def render_adversary_controls() -> np.ndarray:
    _render_header()

    preset = st.selectbox(
        "Load preset",
        list(state.PRESETS.keys()),
        index=list(state.PRESETS.keys()).index(state.get("preset_name", "Nominal")) if state.get("preset_name", "Nominal") in state.PRESETS else 0,
        key="adversary_preset",
    )
    if preset != state.get("preset_name"):
        _preset_to_state(preset)

    if st.button("Reset to nominal", use_container_width=True):
        _preset_to_state("Nominal")

    current = list(state.get("xi", [0.0] * 8))
    updated: List[float] = []
    for index, (key, label, minimum, maximum, default) in enumerate(ORDER):
        start_value = current[index] if index < len(current) else default
        if isinstance(minimum, int) and isinstance(maximum, int):
            value = st.slider(label, min_value=int(minimum), max_value=int(maximum), value=int(round(start_value)), key=f"adv_{key}")
            updated.append(float(value))
        else:
            step = 0.01 if maximum <= 1.0 else 0.1
            value = st.slider(label, min_value=float(minimum), max_value=float(maximum), value=float(start_value), step=step, key=f"adv_{key}")
            updated.append(float(value))

    state.set("xi", updated)
    _render_footer()
    return np.array(updated, dtype=float)
