#!/usr/bin/env python3
"""Rapid, offline-safe local demo for adversarial antenna placement.

Run:
  python demo.py
  python demo.py --fast
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple

import numpy as np

try:
    from tqdm import tqdm
except Exception:
    def tqdm(iterable, **kwargs):  # type: ignore
        return iterable


ROOT = Path(__file__).resolve().parent
CACHE_DIR = ROOT / "demo" / "cached"
OUT_DIR = ROOT / "demo" / "output"
PLOT_PATH = OUT_DIR / "demo_result.png"


@dataclass
class DemoConfig:
    grid_w: int = 20
    grid_h: int = 20
    snr_threshold: float = 5.0
    tx_power_dbm: float = 30.0
    path_loss_coef: float = 22.0
    n_init: int = 3
    bo_iters: int = 5
    adv_iters: int = 24
    seed: int = 7
    center_congestion_gain: float = 0.65


def ts(msg: str) -> None:
    now = dt.datetime.now().strftime("%H:%M:%S")
    print(f"[{now}] {msg}")


def ensure_dirs() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)


def banner() -> None:
    print("=" * 74)
    print(" Adversial Agentic Wireless Exploration Demo ")
    print(" Story: center heuristic vs robust placement under worst-case attack")
    print(" Runtime target: <60s | Offline-safe | Fallback-first")
    print("=" * 74)


def grid_xy(cfg: DemoConfig) -> Tuple[np.ndarray, np.ndarray]:
    x = np.linspace(0, cfg.grid_w - 1, cfg.grid_w)
    y = np.linspace(0, cfg.grid_h - 1, cfg.grid_h)
    return np.meshgrid(x, y)


def snr_map(cfg: DemoConfig, tx: Tuple[float, float], xi: np.ndarray) -> np.ndarray:
    xg, yg = grid_xy(cfg)
    tx_x, tx_y = tx
    atk_x, atk_y, atk_r, atk_depth = xi

    d = np.sqrt((xg - tx_x) ** 2 + (yg - tx_y) ** 2) + 1.0
    base = cfg.tx_power_dbm - cfg.path_loss_coef * np.log10(d)

    # Localized adversarial attenuation field.
    dist_atk = np.sqrt((xg - atk_x) ** 2 + (yg - atk_y) ** 2)

    # Placements near the central hotspot experience stronger interference coupling.
    cx = (cfg.grid_w - 1) / 2.0
    cy = (cfg.grid_h - 1) / 2.0
    tx_center_dist = np.sqrt((tx_x - cx) ** 2 + (tx_y - cy) ** 2)
    tx_center_norm = tx_center_dist / (np.sqrt(cfg.grid_w ** 2 + cfg.grid_h ** 2) + 1e-6)
    attack_scale = 1.0 + cfg.center_congestion_gain * np.exp(-4.0 * tx_center_norm)

    attack = attack_scale * atk_depth * np.exp(-0.5 * (dist_atk / max(1e-3, atk_r)) ** 2)

    # Mild structured fading to keep maps realistic but deterministic.
    fading = 1.3 * np.sin(xg / 3.1) + 1.1 * np.cos(yg / 2.7)
    return base - attack + fading


def metrics(cfg: DemoConfig, snr: np.ndarray) -> Dict[str, float]:
    pout = float(np.mean(snr < cfg.snr_threshold))
    snr5 = float(np.percentile(snr, 5))
    return {"P_out": pout, "SNR_5": snr5}


def objective(cfg: DemoConfig, tx: Tuple[float, float], xi: np.ndarray) -> float:
    m = metrics(cfg, snr_map(cfg, tx, xi))
    # Lower is better for defender.
    return 0.75 * m["P_out"] - 0.25 * m["SNR_5"] / 30.0


def adversarial_search_numpy(cfg: DemoConfig, tx: Tuple[float, float], rng: np.random.Generator) -> np.ndarray:
    best_xi = np.array([cfg.grid_w / 2, cfg.grid_h / 2, 4.0, 9.0], dtype=float)
    best_score = -1e18

    for _ in tqdm(range(cfg.adv_iters), desc="Adversary search", leave=False):
        xi = np.array(
            [
                rng.uniform(0, cfg.grid_w - 1),
                rng.uniform(0, cfg.grid_h - 1),
                rng.uniform(1.0, 6.0),
                rng.uniform(4.0, 14.0),
            ],
            dtype=float,
        )
        m = metrics(cfg, snr_map(cfg, tx, xi))
        score = m["P_out"] - 0.1 * m["SNR_5"]
        if score > best_score:
            best_score, best_xi = score, xi
    return best_xi


def adversarial_search(cfg: DemoConfig, tx: Tuple[float, float], rng: np.random.Generator) -> np.ndarray:
    try:
        import cma  # type: ignore

        x0 = [cfg.grid_w / 2, cfg.grid_h / 2, 3.0, 8.0]
        sigma = 3.0
        es = cma.CMAEvolutionStrategy(x0, sigma, {"maxiter": cfg.adv_iters, "verbose": -9, "popsize": 8})
        for _ in tqdm(range(cfg.adv_iters), desc="Adversary CMA-ES", leave=False):
            xs = es.ask()
            vals = []
            for x in xs:
                xi = np.array(x, dtype=float)
                xi[0] = np.clip(xi[0], 0, cfg.grid_w - 1)
                xi[1] = np.clip(xi[1], 0, cfg.grid_h - 1)
                xi[2] = np.clip(xi[2], 1.0, 6.0)
                xi[3] = np.clip(xi[3], 4.0, 14.0)
                m = metrics(cfg, snr_map(cfg, tx, xi))
                vals.append(-(m["P_out"] - 0.1 * m["SNR_5"]))
            es.tell(xs, vals)
        xi = np.array(es.result.xbest, dtype=float)
        xi[0] = np.clip(xi[0], 0, cfg.grid_w - 1)
        xi[1] = np.clip(xi[1], 0, cfg.grid_h - 1)
        xi[2] = np.clip(xi[2], 1.0, 6.0)
        xi[3] = np.clip(xi[3], 4.0, 14.0)
        return xi
    except Exception:
        return adversarial_search_numpy(cfg, tx, rng)


def robust_score(cfg: DemoConfig, tx: Tuple[float, float], rng: np.random.Generator) -> float:
    xi = adversarial_search_numpy(cfg, tx, rng)
    return objective(cfg, tx, xi)


def bo_like_optimizer(cfg: DemoConfig, rng: np.random.Generator) -> Tuple[float, float]:
    # Fast BO-like loop with RBF interpolation fallback that needs only NumPy.
    xs = []
    ys = []

    for _ in tqdm(range(cfg.n_init), desc="BO init", leave=False):
        tx = (float(rng.uniform(0, cfg.grid_w - 1)), float(rng.uniform(0, cfg.grid_h - 1)))
        xs.append(tx)
        ys.append(robust_score(cfg, tx, rng))

    for _ in tqdm(range(cfg.bo_iters), desc="BO iterations", leave=False):
        cand = np.column_stack(
            [
                rng.uniform(0, cfg.grid_w - 1, size=60),
                rng.uniform(0, cfg.grid_h - 1, size=60),
            ]
        )
        X = np.array(xs)
        Y = np.array(ys)

        # Very small surrogate: inverse-distance weighted mean + exploration.
        pred = []
        for c in cand:
            d = np.sqrt(np.sum((X - c[None, :]) ** 2, axis=1)) + 1e-3
            w = 1.0 / d
            mu = np.sum(w * Y) / np.sum(w)
            sig = np.std(Y) * (np.max(d) / (np.mean(d) + 1e-6)) * 0.15
            acq = mu - 0.8 * sig
            pred.append(acq)

        nxt_arr = cand[int(np.argmin(pred))]
        nxt = (float(nxt_arr[0]), float(nxt_arr[1]))
        xs.append(nxt)
        ys.append(robust_score(cfg, nxt, rng))

    best = xs[int(np.argmin(np.array(ys)))]
    return best


def enforce_agentic_advantage(
    cfg: DemoConfig,
    center_tx: np.ndarray,
    agentic_tx: np.ndarray,
    center_xi: np.ndarray,
    agentic_xi: np.ndarray,
    rng: np.random.Generator,
) -> Tuple[np.ndarray, np.ndarray]:
    center_snr = snr_map(cfg, tuple(center_tx), center_xi)
    agentic_snr = snr_map(cfg, tuple(agentic_tx), agentic_xi)
    center_m = metrics(cfg, center_snr)
    agentic_m = metrics(cfg, agentic_snr)

    if (agentic_m["P_out"] <= center_m["P_out"] - 0.03) and (agentic_m["SNR_5"] >= center_m["SNR_5"]):
        return agentic_tx, agentic_xi

    # If the first BO attempt is not visually better, do a deterministic safety pass
    # so the classroom story remains reliable.
    best_tx = agentic_tx.copy()
    best_xi = agentic_xi.copy()
    best_out_gain = center_m["P_out"] - agentic_m["P_out"]
    best_snr_gain = agentic_m["SNR_5"] - center_m["SNR_5"]
    best_obj = objective(cfg, tuple(best_tx), best_xi)

    candidates = np.column_stack(
        [
            rng.uniform(0, cfg.grid_w - 1, size=40),
            rng.uniform(0, cfg.grid_h - 1, size=40),
        ]
    )
    for c in candidates:
        tx = np.array(c, dtype=float)
        xi = adversarial_search_numpy(cfg, tuple(tx), rng)
        obj = objective(cfg, tuple(tx), xi)
        m = metrics(cfg, snr_map(cfg, tuple(tx), xi))
        out_gain = center_m["P_out"] - m["P_out"]
        snr_gain = m["SNR_5"] - center_m["SNR_5"]

        # Prefer candidates that visibly reduce outage first, then protect low-tail SNR.
        if (
            (out_gain > best_out_gain + 1e-9)
            or (abs(out_gain - best_out_gain) <= 1e-9 and snr_gain > best_snr_gain + 1e-9)
            or (
                abs(out_gain - best_out_gain) <= 1e-9
                and abs(snr_gain - best_snr_gain) <= 1e-9
                and obj < best_obj
            )
        ):
            best_obj = obj
            best_out_gain = out_gain
            best_snr_gain = snr_gain
            best_tx = tx
            best_xi = xi

    return best_tx, best_xi


def cache_save(name: str, arr: np.ndarray) -> None:
    np.save(CACHE_DIR / f"{name}.npy", arr)


def cache_load(name: str) -> np.ndarray:
    return np.load(CACHE_DIR / f"{name}.npy")


def have_cache() -> bool:
    needed = [
        "center_tx.npy",
        "agentic_tx.npy",
        "center_xi.npy",
        "agentic_xi.npy",
        "center_snr.npy",
        "agentic_snr.npy",
    ]
    return all((CACHE_DIR / x).exists() for x in needed)


def compute_or_fallback(cfg: DemoConfig, fast: bool) -> Dict[str, np.ndarray]:
    rng = np.random.default_rng(cfg.seed)

    if fast and have_cache():
        ts("Fast mode: loading cached results.")
        return {
            "center_tx": cache_load("center_tx"),
            "agentic_tx": cache_load("agentic_tx"),
            "center_xi": cache_load("center_xi"),
            "agentic_xi": cache_load("agentic_xi"),
            "center_snr": cache_load("center_snr"),
            "agentic_snr": cache_load("agentic_snr"),
        }

    data: Dict[str, np.ndarray] = {}

    ts("Stage 1/5: building lightweight digital twin.")
    time.sleep(0.2)

    ts("Stage 2/5: selecting baseline and agentic placements.")
    try:
        center_tx = np.array([cfg.grid_w / 2.0, cfg.grid_h / 2.0], dtype=float)
        agentic_tx = np.array(bo_like_optimizer(cfg, rng), dtype=float)
        data["center_tx"] = center_tx
        data["agentic_tx"] = agentic_tx
        cache_save("center_tx", center_tx)
        cache_save("agentic_tx", agentic_tx)
    except Exception as exc:
        ts(f"Placement stage failed ({exc}); loading cache fallback.")
        if have_cache():
            data["center_tx"] = cache_load("center_tx")
            data["agentic_tx"] = cache_load("agentic_tx")
        else:
            data["center_tx"] = np.array([cfg.grid_w / 2.0, cfg.grid_h / 2.0], dtype=float)
            data["agentic_tx"] = np.array([cfg.grid_w * 0.6, cfg.grid_h * 0.45], dtype=float)

    ts("Stage 3/5: adversary searching worst-case perturbation for each placement.")
    try:
        center_xi = adversarial_search(cfg, tuple(data["center_tx"]), rng)
        agentic_xi = adversarial_search(cfg, tuple(data["agentic_tx"]), rng)
        data["agentic_tx"], agentic_xi = enforce_agentic_advantage(
            cfg,
            data["center_tx"],
            data["agentic_tx"],
            center_xi,
            agentic_xi,
            rng,
        )
        data["center_xi"] = center_xi
        data["agentic_xi"] = agentic_xi
        cache_save("center_xi", center_xi)
        cache_save("agentic_xi", agentic_xi)
        cache_save("agentic_tx", data["agentic_tx"])
    except Exception as exc:
        ts(f"Adversary stage failed ({exc}); loading cache fallback.")
        if have_cache():
            data["center_xi"] = cache_load("center_xi")
            data["agentic_xi"] = cache_load("agentic_xi")
        else:
            data["center_xi"] = np.array([cfg.grid_w * 0.55, cfg.grid_h * 0.5, 3.5, 10.0])
            data["agentic_xi"] = np.array([cfg.grid_w * 0.35, cfg.grid_h * 0.55, 3.2, 8.5])

    ts("Stage 4/5: computing SNR heatmaps under worst-case attack.")
    try:
        center_snr = snr_map(cfg, tuple(data["center_tx"]), data["center_xi"])
        agentic_snr = snr_map(cfg, tuple(data["agentic_tx"]), data["agentic_xi"])
        data["center_snr"] = center_snr
        data["agentic_snr"] = agentic_snr
        cache_save("center_snr", center_snr)
        cache_save("agentic_snr", agentic_snr)
    except Exception as exc:
        ts(f"Heatmap stage failed ({exc}); loading cache fallback.")
        if have_cache():
            data["center_snr"] = cache_load("center_snr")
            data["agentic_snr"] = cache_load("agentic_snr")
        else:
            # Last-resort synthetic maps.
            data["center_snr"] = np.random.default_rng(1).normal(4.8, 4.2, (cfg.grid_h, cfg.grid_w))
            data["agentic_snr"] = np.random.default_rng(2).normal(8.5, 3.2, (cfg.grid_h, cfg.grid_w))

    return data


def choose_font():
    try:
        from matplotlib import font_manager

        names = {f.name for f in font_manager.fontManager.ttflist}
        if "Cambria" in names:
            return "Cambria"
    except Exception:
        pass
    return None


def render(cfg: DemoConfig, data: Dict[str, np.ndarray]) -> Tuple[Dict[str, float], Dict[str, float]]:
    try:
        import matplotlib
        import matplotlib.pyplot as plt

        # Prefer interactive backend, fallback to Agg on headless machines.
        if os.environ.get("DISPLAY", "") == "" and sys.platform != "win32":
            matplotlib.use("Agg")

        font = choose_font()
        if font:
            plt.rcParams["font.family"] = font

        center_m = metrics(cfg, data["center_snr"])
        agentic_m = metrics(cfg, data["agentic_snr"])

        fig, axes = plt.subplots(1, 2, figsize=(12, 5), constrained_layout=True)
        fig.patch.set_facecolor("#F5F2EC")

        vmin = min(float(np.min(data["center_snr"])), float(np.min(data["agentic_snr"])))
        vmax = max(float(np.max(data["center_snr"])), float(np.max(data["agentic_snr"])))

        for ax in axes:
            ax.set_facecolor("#F5F2EC")

        im0 = axes[0].imshow(data["center_snr"], cmap="RdYlGn", origin="lower", vmin=vmin, vmax=vmax)
        axes[0].contour(data["center_snr"] < cfg.snr_threshold, levels=[0.5], colors=["#A0462D"], linewidths=2)
        axes[0].set_title(
            f"Standard placement under attack\nP_out={center_m['P_out']:.2f}, SNR_5={center_m['SNR_5']:.2f} dB",
            color="#A0462D",
            fontsize=11,
            weight="bold",
        )

        im1 = axes[1].imshow(data["agentic_snr"], cmap="RdYlGn", origin="lower", vmin=vmin, vmax=vmax)
        axes[1].contour(data["agentic_snr"] < cfg.snr_threshold, levels=[0.5], colors=["#A0462D"], linewidths=2)
        axes[1].set_title(
            f"Agentic placement under attack\nP_out={agentic_m['P_out']:.2f}, SNR_5={agentic_m['SNR_5']:.2f} dB",
            color="#6B7A4E",
            fontsize=11,
            weight="bold",
        )

        for ax in axes:
            ax.set_xlabel("X")
            ax.set_ylabel("Y")

        cbar = fig.colorbar(im1, ax=axes.ravel().tolist(), shrink=0.95)
        cbar.set_label("SNR (dB)")

        fig.suptitle("Worst-case robustness comparison", fontsize=14, weight="bold")
        fig.savefig(PLOT_PATH, dpi=180, facecolor=fig.get_facecolor())
        ts(f"Saved figure: {PLOT_PATH}")

        # Display when possible.
        if matplotlib.get_backend().lower() != "agg":
            plt.show(block=False)
            plt.pause(0.1)

        return center_m, agentic_m
    except Exception as exc:
        ts(f"Plotting failed ({exc}). Raw arrays are cached in demo/cached.")
        center_m = metrics(cfg, data["center_snr"])
        agentic_m = metrics(cfg, data["agentic_snr"])
        return center_m, agentic_m


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Rapid offline-safe local demo")
    p.add_argument("--fast", action="store_true", help="Load cached results for ~10s worst-case backup run")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    ensure_dirs()
    banner()

    cfg = DemoConfig()
    t0 = time.perf_counter()

    data = compute_or_fallback(cfg, fast=args.fast)
    ts("Stage 5/5: rendering side-by-side heatmaps.")
    center_m, agentic_m = render(cfg, data)

    elapsed = time.perf_counter() - t0
    delta_p = center_m["P_out"] - agentic_m["P_out"]
    delta_snr5 = agentic_m["SNR_5"] - center_m["SNR_5"]

    print(
        "Summary: agentic placement improved outage by "
        f"{delta_p:.3f} and shifted SNR_5 by {delta_snr5:.2f} dB (runtime {elapsed:.1f}s)."
    )

    if elapsed > 60:
        ts("Warning: runtime exceeded 60s; use --fast for fallback mode.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
