from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Dict, List

import streamlit as st


DEFAULTS: Dict[str, Any] = {
    "placement": (9.5, 9.5, 18.0),
    "xi": [0.0] * 8,
    "mode": "Explore",
    "narration_log": [],
    "preset_name": "Nominal",
    "last_signature": None,
}

PRESETS: Dict[str, List[float]] = {
    "Nominal": [0.0, 0.0, 0.0, 0.0, 20.0, 0.0, 0.45, 0.0],
    "Jamming": [5.0, 0.6, 16.0, 0.0, 60.0, 14.0, 0.35, 0.1],
    "Geomagnetic storm": [0.0, 0.15, 2.0, 9.0, 90.0, 8.0, 0.55, 0.1],
    "Urban occlusion": [0.0, 0.05, 3.0, 0.0, 30.0, 5.0, 0.72, 0.88],
}


def initialize() -> None:
    for key, value in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = deepcopy(value)


def get(key: str, default: Any = None) -> Any:
    initialize()
    return st.session_state.get(key, default)


def set(key: str, value: Any) -> None:
    initialize()
    st.session_state[key] = value


def set_many(values: Dict[str, Any]) -> None:
    initialize()
    for key, value in values.items():
        st.session_state[key] = value


def append_narration(level: str, text: str) -> None:
    initialize()
    log = list(st.session_state.get("narration_log", []))
    log.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "level": level,
            "text": text,
        }
    )
    st.session_state["narration_log"] = log


def get_narration_log() -> List[Dict[str, str]]:
    initialize()
    return list(st.session_state.get("narration_log", []))


def build_narration_text() -> str:
    initialize()
    lines: List[str] = []
    for entry in get_narration_log():
        lines.append(f"[{entry.get('timestamp', '')}] {entry.get('level', 'info').upper()}: {entry.get('text', '')}")
    return "\n".join(lines)


def set_narration_log(entries: List[Dict[str, str]]) -> None:
    initialize()
    st.session_state["narration_log"] = list(entries)


def apply_preset(name: str) -> List[float]:
    initialize()
    preset = PRESETS.get(name, PRESETS["Nominal"])
    st.session_state["xi"] = list(preset)
    st.session_state["preset_name"] = name
    return list(preset)


def reset_nominal() -> List[float]:
    return apply_preset("Nominal")
