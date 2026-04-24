#!/usr/bin/env python3
"""Streamlit UI for the rapid wireless stress-test demo."""

from __future__ import annotations

import streamlit as st
import matplotlib.pyplot as plt
import numpy as np

from demo import DemoConfig, compute_or_fallback, ensure_dirs, metrics


st.set_page_config(page_title="Adversial Agentic Wireless Exploration", layout="wide")


def build_figure(cfg: DemoConfig, center_snr: np.ndarray, agentic_snr: np.ndarray):
    center_m = metrics(cfg, center_snr)
    agentic_m = metrics(cfg, agentic_snr)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5), constrained_layout=True)
    fig.patch.set_facecolor("#F5F2EC")

    vmin = min(float(np.min(center_snr)), float(np.min(agentic_snr)))
    vmax = max(float(np.max(center_snr)), float(np.max(agentic_snr)))

    for ax in axes:
        ax.set_facecolor("#F5F2EC")

    im0 = axes[0].imshow(center_snr, cmap="RdYlGn", origin="lower", vmin=vmin, vmax=vmax)
    axes[0].contour(center_snr < cfg.snr_threshold, levels=[0.5], colors=["#A0462D"], linewidths=2)
    axes[0].set_title(
        f"Standard placement under attack\nP_out={center_m['P_out']:.2f}, SNR_5={center_m['SNR_5']:.2f} dB",
        color="#A0462D",
        fontsize=11,
        weight="bold",
    )

    axes[1].imshow(agentic_snr, cmap="RdYlGn", origin="lower", vmin=vmin, vmax=vmax)
    axes[1].contour(agentic_snr < cfg.snr_threshold, levels=[0.5], colors=["#A0462D"], linewidths=2)
    axes[1].set_title(
        f"Agentic placement under attack\nP_out={agentic_m['P_out']:.2f}, SNR_5={agentic_m['SNR_5']:.2f} dB",
        color="#6B7A4E",
        fontsize=11,
        weight="bold",
    )

    for ax in axes:
        ax.set_xlabel("X")
        ax.set_ylabel("Y")

    cbar = fig.colorbar(im0, ax=axes.ravel().tolist(), shrink=0.95)
    cbar.set_label("SNR (dB)")
    fig.suptitle("Worst-case robustness comparison", fontsize=14, weight="bold")
    return fig, center_m, agentic_m


@st.cache_data(show_spinner=False)
def run_demo(fast: bool, seed: int, grid_w: int, grid_h: int, n_init: int, bo_iters: int, adv_iters: int):
    cfg = DemoConfig(
        seed=seed,
        grid_w=grid_w,
        grid_h=grid_h,
        n_init=n_init,
        bo_iters=bo_iters,
        adv_iters=adv_iters,
    )
    data = compute_or_fallback(cfg, fast=fast)
    return cfg, data


def main() -> None:
    ensure_dirs()

    st.markdown("## Adversial Agentic Wireless Exploration")
    st.caption("Center heuristic vs robust placement under worst-case adversarial conditions")

    with st.sidebar:
        st.markdown("### Controls")
        fast = st.toggle("Fast cached mode", value=True)
        seed = st.number_input("Seed", min_value=0, max_value=9999, value=7, step=1)
        grid_w = st.slider("Grid width", min_value=16, max_value=32, value=20)
        grid_h = st.slider("Grid height", min_value=16, max_value=32, value=20)
        n_init = st.slider("BO init points", min_value=2, max_value=8, value=3)
        bo_iters = st.slider("BO iterations", min_value=2, max_value=12, value=5)
        adv_iters = st.slider("Adversary iterations", min_value=8, max_value=40, value=24)
        run = st.button("Run demo", type="primary")

    st.info("Tip: keep fast mode ON for Q&A reliability. Turn it OFF for live recompute.")

    if run:
        with st.spinner("Running robust demo pipeline..."):
            cfg, data = run_demo(
                fast=fast,
                seed=int(seed),
                grid_w=int(grid_w),
                grid_h=int(grid_h),
                n_init=int(n_init),
                bo_iters=int(bo_iters),
                adv_iters=int(adv_iters),
            )
            fig, center_m, agentic_m = build_figure(cfg, data["center_snr"], data["agentic_snr"])

        st.pyplot(fig, clear_figure=True)

        delta_p = center_m["P_out"] - agentic_m["P_out"]
        delta_snr5 = agentic_m["SNR_5"] - center_m["SNR_5"]

        c1, c2, c3 = st.columns(3)
        c1.metric("Outage improvement", f"{delta_p:.3f}")
        c2.metric("SNR_5 shift (dB)", f"{delta_snr5:.2f}")
        c3.metric("Mode", "fast cache" if fast else "live compute")

        st.success("Demo rendered. You can now narrate attacker vs defender behavior live.")
    else:
        st.write("Click **Run demo** to generate the side-by-side heatmaps.")


if __name__ == "__main__":
    main()
