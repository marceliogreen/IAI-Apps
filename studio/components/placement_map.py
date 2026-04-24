from __future__ import annotations

from typing import Sequence, Tuple

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from studio import state
from studio.theme import GOLD, GOLD_SOFT, IVORY, INK, SLATE, TEAL, TEAL_SOFT


GRID_W = 20
GRID_H = 20


def _heatmap_axes(ax, snr_grid: np.ndarray) -> None:
    vmin = float(np.min(snr_grid))
    vmax = float(np.max(snr_grid))
    ax.imshow(snr_grid, cmap="RdYlGn", origin="lower", vmin=vmin, vmax=vmax)
    ax.set_facecolor(IVORY)
    ax.set_title("Placement map", color=INK, fontsize=12, weight="bold")
    ax.set_xlabel("X", color=INK)
    ax.set_ylabel("Y", color=INK)
    ax.tick_params(colors=SLATE, labelsize=8)


def _draw_placement(ax, placement: Tuple[float, float, float]) -> None:
    x, y, _ = placement
    ax.scatter([x], [y], s=240, facecolor=GOLD, edgecolor=IVORY, linewidth=2.2, zorder=5)
    ax.scatter([x], [y], s=460, facecolor="none", edgecolor=GOLD_SOFT, linewidth=2.4, zorder=4)


def render_placement_map(snr_grid: np.ndarray) -> Tuple[float, float, float]:
    current = state.get("placement")
    height = float(current[2])
    xg = int(round(current[0]))
    yg = int(round(current[1]))

    st.markdown('<div class="studio-card"><div class="studio-card-title">Placement</div>', unsafe_allow_html=True)
    fig, ax = plt.subplots(figsize=(6.6, 5.5), constrained_layout=True)
    fig.patch.set_facecolor(IVORY)
    _heatmap_axes(ax, snr_grid)
    _draw_placement(ax, current)
    ax.set_xlim(-0.5, GRID_W - 0.5)
    ax.set_ylim(-0.5, GRID_H - 0.5)
    st.pyplot(fig, clear_figure=True)

    st.caption("Click-to-place support is not available in this environment, so the controls below act as the picker.")
    c1, c2 = st.columns(2)
    with c1:
        x_choice = st.selectbox("X cell", list(range(GRID_W)), index=max(0, min(GRID_W - 1, xg)), key="placement_x_choice")
    with c2:
        y_choice = st.selectbox("Y cell", list(range(GRID_H)), index=max(0, min(GRID_H - 1, yg)), key="placement_y_choice")

    height = st.slider("Height (m)", min_value=15, max_value=120, value=int(round(height)), key="placement_height_choice")
    st.markdown("</div>", unsafe_allow_html=True)
    placement = (float(x_choice), float(y_choice), float(height))
    state.set("placement", placement)
    return placement
