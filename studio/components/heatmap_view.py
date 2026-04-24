from __future__ import annotations

from typing import Dict, Tuple

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from studio.theme import GOLD, GOLD_SOFT, IVORY, INK, SLATE, TEAL, TEAL_SOFT


def render_heatmap_view(snr_grid: np.ndarray, placement: Tuple[float, float, float], metrics: Dict[str, float]):
    title = (
        f"P_out: {metrics['P_out']:.2f}  |  SNR_5: {metrics['SNR_5']:.1f} dB  |  "
        f"Worst-case loss: {metrics['worst_case_loss']:.1f}"
    )

    fig, ax = plt.subplots(figsize=(12, 6.8), constrained_layout=True)
    fig.patch.set_facecolor(IVORY)
    ax.set_facecolor(IVORY)

    vmin = float(np.min(snr_grid))
    vmax = float(np.max(snr_grid))
    image = ax.imshow(snr_grid, cmap="RdYlGn", origin="lower", vmin=vmin, vmax=vmax)
    ax.set_title(title, color=TEAL, fontsize=14, weight="bold", pad=12)
    ax.set_xlabel("Grid X", color=INK)
    ax.set_ylabel("Grid Y", color=INK)
    ax.tick_params(colors=SLATE)

    x, y, _ = placement
    ax.scatter([x], [y], s=130, facecolor=GOLD, edgecolor=IVORY, linewidth=1.8, zorder=4)
    ax.scatter([x], [y], s=320, facecolor="none", edgecolor=GOLD_SOFT, linewidth=2.0, zorder=3)
    ax.contour(snr_grid < 5.0, levels=[0.5], colors=[TEAL], linewidths=1.6, alpha=0.9)

    colorbar = fig.colorbar(image, ax=ax, shrink=0.92)
    colorbar.set_label("SNR (dB)", color=INK)
    colorbar.ax.yaxis.set_tick_params(color=SLATE)
    plt.setp(colorbar.ax.get_yticklabels(), color=SLATE)
    return fig
