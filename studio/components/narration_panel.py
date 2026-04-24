from __future__ import annotations

from typing import Dict, List

import streamlit as st

from studio import state
from studio.theme import GOLD, INK, IVORY, STONE, TEAL


LEVEL_CLASS = {
    "info": "info",
    "agent": "agent",
    "sim": "sim",
    "optimizer": "optimizer",
}

LEVEL_LABEL = {
    "info": INK,
    "agent": GOLD,
    "sim": STONE,
    "optimizer": GOLD,
}


def render_narration_panel() -> None:
    with st.expander("What's happening", expanded=True):
        entries: List[Dict[str, str]] = list(state.get("narration_log", []))
        if not entries:
            st.caption("Narration will appear here as you move the placement or adversary controls.")
        else:
            for entry in reversed(entries):
                level = entry.get("level", "info")
                level_class = LEVEL_CLASS.get(level, "info")
                border = LEVEL_LABEL.get(level, INK)
                st.markdown(
                    f"""
                    <div class="narration-entry {level_class}" style="border-left-color: {border};">
                      <div class="narration-ts">{entry.get('timestamp', '')} · {level.upper()}</div>
                      <div>{entry.get('text', '')}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        export_text = state.build_narration_text()
        st.download_button(
            "Export narration",
            data=export_text.encode("utf-8"),
            file_name="adversial_agentic_wireless_exploration_narration.txt",
            mime="text/plain",
            use_container_width=True,
        )
