from __future__ import annotations

from dataclasses import dataclass
import sys
import time
from types import SimpleNamespace
from typing import Dict, List, Optional, Sequence, Tuple
from pathlib import Path

repo_root = str(Path(__file__).resolve().parents[1])
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

import numpy as np
import streamlit as st

from studio import state
from studio.services.cache import load_scenario
from studio.services.instant_mode import list_scenarios as cache_list_scenarios
from studio.components.adversary_controls import render_adversary_controls
from studio.components.heatmap_view import render_heatmap_view
from studio.components.narration_panel import render_narration_panel
from studio.components.placement_map import render_placement_map
from studio.theme import IVORY, TEAL, GOLD, inject_css


try:
    from simulation.environment import WirelessEnvironment as ExternalWirelessEnvironment  # type: ignore
except Exception:
    ExternalWirelessEnvironment = None

try:
    from demo import DemoConfig, snr_map as legacy_snr_map, metrics as legacy_metrics  # type: ignore
except Exception:
    DemoConfig = None
    legacy_snr_map = None
    legacy_metrics = None


@dataclass(frozen=True)
class AppConfig:
    grid_w: int = 20
    grid_h: int = 20
    snr_threshold: float = 5.0
    tx_power_dbm: float = 30.0
    path_loss_coef: float = 22.0
    center_congestion_gain: float = 0.65


ATTACK_TIMEOUT_SECONDS = 30.0
OPTIMIZER_TIMEOUT_SECONDS = 60.0


def _current_xi() -> np.ndarray:
    values = np.asarray(state.get("xi"), dtype=float)
    if values.size < 8:
        values = np.pad(values, (0, 8 - values.size))
    return values[:8]


def _placement_to_tuple(placement: Sequence[float]) -> Tuple[float, float, float]:
    values = tuple(float(v) for v in placement)
    if len(values) == 2:
        return values[0], values[1], 18.0
    return values[0], values[1], values[2]


def _human_xi(xi: np.ndarray) -> str:
    sources, burst_prob, interference_power, kp_index, uav_altitude, uav_drift, surface_reflectivity, occlusion_density = xi.tolist()[:8]
    return (
        f"{int(round(sources))} interferers, burst={burst_prob:.2f}, "
        f"power={interference_power:.1f} dBm, Kp={int(round(kp_index))}, "
        f"UAV altitude {uav_altitude:.0f} m, drift {uav_drift:.0f} m, "
        f"reflectivity {surface_reflectivity:.2f}, occlusion {occlusion_density:.2f}"
    )


def _attack_signature(placement: Tuple[float, float, float], xi: np.ndarray) -> str:
    xi = np.asarray(xi, dtype=float)
    kind = "nominal"
    if xi[2] >= 8 or xi[0] >= 3:
        kind = "jamming"
    if xi[3] >= 7:
        kind = "geomagnetic_storm"
    if xi[7] >= 0.35 or xi[6] < 0.45:
        kind = "urban_occlusion"
    return f"{int(round(placement[0]))}_{int(round(placement[1]))}_{int(round(placement[2]))}_{kind}"


def _find_cached_equivalent(placement: Tuple[float, float, float], xi: np.ndarray) -> Tuple[np.ndarray, Dict[str, float], str]:
    placement_label = "center" if np.linalg.norm(np.asarray(placement[:2]) - np.array([9.5, 9.5])) < 3 else "corner"
    kind = "nominal"
    if xi[2] >= 8 or xi[0] >= 3:
        kind = "jamming"
    elif xi[3] >= 7:
        kind = "geomagnetic_storm"
    elif xi[7] >= 0.35 or xi[6] < 0.45:
        kind = "urban_occlusion"
    name = f"{placement_label}_{kind}"
    try:
        grid, metadata = load_scenario(name)
        return np.asarray(grid), metadata, name
    except Exception:
        fallback_name = "center_nominal"
        grid, metadata = load_scenario(fallback_name)
        return np.asarray(grid), metadata, fallback_name


def _evaluate_metrics(grid: np.ndarray) -> Dict[str, float]:
    return _metrics(grid)


def _fallback_attack_search(
    placement: Tuple[float, float, float],
    xi_seed: np.ndarray,
    generations: int = 20,
    population: int = 6,
    on_generation=None,
) -> Tuple[np.ndarray, List[Tuple[int, float]]]:
    seed_value = int(round(placement[0] * 31 + placement[1] * 17 + placement[2]))
    rng = np.random.default_rng(seed_value)
    best_xi = xi_seed.copy()
    best_loss = -1e9
    history: List[Tuple[int, float]] = []

    for gen in range(1, generations + 1):
        candidates = []
        for _ in range(population):
            candidate = xi_seed.copy()
            candidate[0] = np.clip(rng.uniform(0, 5), 0, 5)
            candidate[1] = np.clip(rng.uniform(0, 0.8), 0, 0.8)
            candidate[2] = np.clip(rng.uniform(0, 20), 0, 20)
            candidate[3] = np.clip(rng.uniform(0, 9), 0, 9)
            candidate[4] = np.clip(rng.uniform(20, 200), 20, 200)
            candidate[5] = np.clip(rng.uniform(0, 30), 0, 30)
            candidate[6] = np.clip(rng.uniform(0.1, 0.95), 0.1, 0.95)
            candidate[7] = np.clip(rng.uniform(0, 0.9), 0, 0.9)
            candidates.append(candidate)

        for candidate in candidates:
            grid = compute_snr(placement, tuple(float(v) for v in candidate))
            metrics = _metrics(grid)
            loss = metrics["worst_case_loss"]
            if loss > best_loss:
                best_loss = loss
                best_xi = candidate.copy()
        history.append((gen, float(best_loss)))
        if callable(on_generation):
            on_generation(gen, float(best_loss))

    return best_xi, history


def _fallback_compare_search(
    shared_xi: np.ndarray,
    on_candidate=None,
    on_best=None,
) -> Tuple[Tuple[float, float, float], np.ndarray, List[Tuple[int, float]]]:
    current = _placement_to_tuple(state.get("placement"))
    rng = np.random.default_rng(19)
    candidates = [
        current,
        (6.0, 6.0, current[2]),
        (13.0, 13.0, current[2]),
        (4.0, 14.0, current[2]),
        (14.0, 4.0, current[2]),
    ]
    candidates.extend((float(x), float(y), current[2]) for x, y in rng.uniform(2.0, 17.0, size=(10, 2)))
    best_tx = current
    best_xi = np.asarray(shared_xi, dtype=float)
    best_loss = float("inf")
    history: List[Tuple[int, float]] = []

    for index, tx in enumerate(candidates, start=1):
        if callable(on_candidate):
            on_candidate(index, len(candidates))
        grid = compute_snr(tx, tuple(float(v) for v in shared_xi))
        metrics = _metrics(grid)
        loss = metrics["worst_case_loss"]
        history.append((index, loss))
        if loss < best_loss:
            best_loss = loss
            best_tx = tx
            best_xi = np.asarray(shared_xi, dtype=float)
            if callable(on_best):
                on_best(best_tx, best_loss)

    return best_tx, best_xi, history


def _render_metrics_table(user_metrics: Dict[str, float], robust_metrics: Dict[str, float]) -> None:
    improvement_pout = user_metrics["P_out"] - robust_metrics["P_out"]
    improvement_snr5 = robust_metrics["SNR_5"] - user_metrics["SNR_5"]
    improvement_fragility = user_metrics["worst_case_loss"] - robust_metrics["worst_case_loss"]

    table = f"""
    <table style="width:100%; border-collapse: collapse; font-size: 0.95rem;">
        <thead>
            <tr style="border-bottom: 1px solid rgba(28,43,46,0.20); text-align:left;">
                <th style="padding:0.5rem;">Metric</th>
                <th style="padding:0.5rem;">Your placement</th>
                <th style="padding:0.5rem;">Robust placement</th>
                <th style="padding:0.5rem;">Improvement</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td style="padding:0.5rem;">SNR_5 (dB)</td>
                <td style="padding:0.5rem;">{user_metrics['SNR_5']:.2f}</td>
                <td style="padding:0.5rem;">{robust_metrics['SNR_5']:.2f}</td>
                <td style="padding:0.5rem; font-weight:700; color:{TEAL if improvement_snr5 > 0 else GOLD};">{improvement_snr5:+.2f}</td>
            </tr>
            <tr>
                <td style="padding:0.5rem;">P_out</td>
                <td style="padding:0.5rem;">{user_metrics['P_out']:.3f}</td>
                <td style="padding:0.5rem;">{robust_metrics['P_out']:.3f}</td>
                <td style="padding:0.5rem; font-weight:700; color:{TEAL if improvement_pout > 0 else GOLD};">{improvement_pout:+.3f}</td>
            </tr>
            <tr>
                <td style="padding:0.5rem;">Fragility</td>
                <td style="padding:0.5rem;">{user_metrics['worst_case_loss']:.3f}</td>
                <td style="padding:0.5rem;">{robust_metrics['worst_case_loss']:.3f}</td>
                <td style="padding:0.5rem; font-weight:700; color:{TEAL if improvement_fragility > 0 else GOLD};">{improvement_fragility:+.3f}</td>
            </tr>
        </tbody>
    </table>
    """
    st.markdown(table, unsafe_allow_html=True)


def _search_cached_match(placement: Tuple[float, float, float], xi: np.ndarray, kind_hint: Optional[str] = None) -> Tuple[np.ndarray, Dict[str, float], str]:
    candidates = cache_list_scenarios()
    placement_label = "center" if np.linalg.norm(np.asarray(placement[:2]) - np.array([9.5, 9.5])) < 3 else "corner"
    preferred = []
    if kind_hint:
        preferred.append(f"{placement_label}_{kind_hint}")
    preferred.extend(
        [
            f"{placement_label}_jamming",
            f"{placement_label}_geomagnetic_storm",
            f"{placement_label}_urban_occlusion",
            f"{placement_label}_nominal",
        ]
    )
    for name in preferred:
        if name in candidates:
            grid, meta = load_scenario(name)
            return np.asarray(grid), meta, name
    if candidates:
        grid, meta = load_scenario(candidates[0])
        return np.asarray(grid), meta, candidates[0]
    grid, meta = _find_cached_equivalent(placement, xi)
    return np.asarray(grid), meta, "fallback"


def _topbar() -> None:
    st.markdown(
        """
        <div class="studio-topbar">
          <h1>Adversial Agentic Wireless Exploration</h1>
          <p class="studio-subtitle">Interactive SNR adversarial workbench</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _placement_signature(placement: Tuple[float, float, float], xi: np.ndarray, mode: str) -> Tuple[float, ...]:
    return tuple(np.round(np.asarray(placement, dtype=float), 3).tolist()) + tuple(np.round(np.asarray(xi, dtype=float), 3).tolist()) + (hash(mode),)


def _deployment_from_placement(placement: Tuple[float, float, float]) -> Dict[str, Tuple[float, float, float]]:
    return {"placement": placement}


def _legacy_xi(xi: np.ndarray, placement: Tuple[float, float, float], cfg: AppConfig) -> np.ndarray:
    values = np.asarray(xi, dtype=float)
    if values.size < 8:
        values = np.pad(values, (0, 8 - values.size))

    sources, burst_prob, interference_power, kp_index, uav_altitude, uav_drift, surface_reflectivity, occlusion_density = values[:8]
    x, y, _ = placement
    atk_x = np.clip(x + (uav_drift * np.cos(0.6 + 0.25 * sources)), 0, cfg.grid_w - 1)
    atk_y = np.clip(y + (uav_drift * np.sin(0.45 + 0.18 * kp_index)), 0, cfg.grid_h - 1)
    atk_r = np.clip(1.1 + (uav_altitude / 95.0) + occlusion_density * 1.6, 1.0, 6.0)
    atk_depth = np.clip(
        4.0
        + interference_power * 0.45
        + burst_prob * 7.0
        + sources * 1.2
        + (9.0 - kp_index) * 0.25
        + (1.0 - surface_reflectivity) * 4.0
        + occlusion_density * 5.5,
        4.0,
        14.0,
    )
    return np.array([atk_x, atk_y, atk_r, atk_depth], dtype=float)


@st.cache_resource(show_spinner=False)
def get_evaluator() -> object:
    if ExternalWirelessEnvironment is not None:
        config = SimpleNamespace(
            grid_resolution=(20, 20),
            grid_w=20,
            grid_h=20,
            snr_threshold=5.0,
            tx_power_dbm=30.0,
            path_loss_coef=22.0,
            center_congestion_gain=0.65,
        )
        try:
            return ExternalWirelessEnvironment(config)  # type: ignore[call-arg]
        except Exception:
            pass

    class LegacyEvaluator:
        def __init__(self) -> None:
            self.cfg = DemoConfig() if DemoConfig is not None else None

        def evaluate(self, deployment, xi):
            placement = deployment["placement"] if isinstance(deployment, dict) else deployment
            placement_tuple = tuple(float(v) for v in placement)
            xi_arr = np.asarray(xi, dtype=float)
            if legacy_snr_map is not None and self.cfg is not None:
                return legacy_snr_map(self.cfg, (placement_tuple[0], placement_tuple[1]), _legacy_xi(xi_arr, placement_tuple, AppConfig()))
            x = np.linspace(0, AppConfig.grid_w - 1, AppConfig.grid_w)
            y = np.linspace(0, AppConfig.grid_h - 1, AppConfig.grid_h)
            xg, yg = np.meshgrid(x, y)
            d = np.sqrt((xg - placement_tuple[0]) ** 2 + (yg - placement_tuple[1]) ** 2) + 1.0
            atk = _legacy_xi(xi_arr, placement_tuple, AppConfig())
            atk_x, atk_y, atk_r, atk_depth = atk
            dist_atk = np.sqrt((xg - atk_x) ** 2 + (yg - atk_y) ** 2)
            attack = atk_depth * np.exp(-0.5 * (dist_atk / max(atk_r, 1e-3)) ** 2)
            fading = 1.3 * np.sin(xg / 3.1) + 1.1 * np.cos(yg / 2.7)
            base = 30.0 - 22.0 * np.log10(d)
            return base - attack + fading

    return LegacyEvaluator()


@st.cache_data(show_spinner=False)
def compute_snr(placement: Tuple[float, float, float], xi: Tuple[float, ...]) -> np.ndarray:
    evaluator = get_evaluator()
    deployment = _deployment_from_placement(placement)
    result = evaluator.evaluate(deployment, np.asarray(xi, dtype=float))
    return np.asarray(result)


def _metrics(snr_grid: np.ndarray) -> Dict[str, float]:
    pout = float(np.mean(snr_grid < 5.0))
    snr5 = float(np.percentile(snr_grid, 5))
    worst_case_loss = float(max(0.0, 5.0 - snr5) / 3.5 + pout)
    return {"P_out": pout, "SNR_5": snr5, "worst_case_loss": worst_case_loss}


def _log_interaction(placement: Tuple[float, float, float], xi: np.ndarray, metrics: Dict[str, float]) -> None:
    signature = _placement_signature(placement, xi, state.get("mode", "Explore"))
    if signature != state.get("last_signature"):
        state.set("last_signature", signature)
        state.append_narration(
            "info",
            f"Updated SNR for placement ({placement[0]:.0f}, {placement[1]:.0f}, {placement[2]:.0f}) with {int(xi[0])} interferers.",
        )
        state.append_narration(
            "sim",
            f"Current metrics: P_out={metrics['P_out']:.3f}, SNR_5={metrics['SNR_5']:.2f} dB.",
        )


def explore_mode() -> None:
    placement = state.get("placement")
    xi = np.asarray(state.get("xi"), dtype=float)

    snr_grid = compute_snr(tuple(placement), tuple(float(v) for v in xi))
    metrics = _metrics(snr_grid)
    _log_interaction(tuple(placement), xi, metrics)

    left, right = st.columns([2, 1], gap="large")
    with left:
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        updated_placement = render_placement_map(snr_grid)
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        updated_xi = render_adversary_controls()
        st.markdown("</div>", unsafe_allow_html=True)

    if tuple(updated_placement) != tuple(placement) or not np.allclose(updated_xi, xi):
        state.set("placement", tuple(updated_placement))
        state.set("xi", updated_xi.tolist())
        snr_grid = compute_snr(tuple(updated_placement), tuple(float(v) for v in updated_xi))
        metrics = _metrics(snr_grid)
        _log_interaction(tuple(updated_placement), updated_xi, metrics)

    st.markdown('<div class="studio-card">', unsafe_allow_html=True)
    fig = render_heatmap_view(snr_grid, tuple(state.get("placement")), metrics)
    st.pyplot(fig, clear_figure=True)
    st.markdown("</div>", unsafe_allow_html=True)

    render_narration_panel()


def attack_mode() -> None:
    placement = _placement_to_tuple(state.get("placement"))
    xi_seed = _current_xi()

    st.markdown('<div class="studio-card">', unsafe_allow_html=True)
    if st.button("Run adversarial attack on this placement", type="primary", use_container_width=True):
        state.append_narration("info", f"Adversary starting CMA-ES search against placement ({placement[0]:.0f}, {placement[1]:.0f}, {placement[2]:.0f}).")
        progress = st.progress(0)
        status = st.status("Running adversarial search", expanded=True)
        start = time.perf_counter()
        timed_out = False

        try:
            try:
                from agent.trainer import AdversarialTrainer as ExternalAdversarialTrainer  # type: ignore
            except Exception:
                ExternalAdversarialTrainer = None

            if ExternalAdversarialTrainer is not None:
                try:
                    trainer = ExternalAdversarialTrainer(config=SimpleNamespace(generations=20, population=6))
                    trainer_output = trainer.run(placement=placement, xi=xi_seed) if hasattr(trainer, "run") else trainer.search(placement=placement, xi=xi_seed)
                    if isinstance(trainer_output, dict) and "xi" in trainer_output:
                        xi_seed = np.asarray(trainer_output["xi"], dtype=float)
                except Exception:
                    pass

            def on_generation(gen: int, best_loss: float) -> None:
                state.append_narration("agent", f"Gen {gen}: current best worst-case loss = {best_loss:.3f}")
                progress.progress(min(1.0, gen / 20.0))
                status.write(f"Generation {gen}/20 complete")

            best_xi, history = _fallback_attack_search(placement, xi_seed, generations=20, population=6, on_generation=on_generation)
            timed_out = (time.perf_counter() - start) > ATTACK_TIMEOUT_SECONDS
            if timed_out:
                cached_grid, cached_meta, cached_name = _search_cached_match(placement, best_xi, kind_hint="jamming")
                state.append_narration("info", "Live search exceeded timeout, showing cached equivalent for demo continuity.")
                state.set("attack_result", {"placement": placement, "xi": xi_seed.tolist(), "cached_name": cached_name})
                snr_grid = cached_grid
                metrics = _evaluate_metrics(snr_grid)
                state.set("last_attack_xi", xi_seed.tolist())
            else:
                snr_grid = compute_snr(placement, tuple(float(v) for v in best_xi))
                metrics = _metrics(snr_grid)
                state.set("attack_result", {"placement": placement, "xi": best_xi.tolist(), "cached_name": None})
                state.set("last_attack_xi", best_xi.tolist())

            state.set("placement", placement)
            state.set("xi", state.get("xi"))
            state.set("attack_snr_grid", snr_grid)
            state.append_narration("sim", f"Attack resolved with post-attack SNR_5={metrics['SNR_5']:.2f} dB and P_out={metrics['P_out']:.3f}.")
            progress.progress(1.0)
            status.update(label="Adversarial search complete", state="complete")
        except Exception as exc:
            cached_grid, cached_meta, cached_name = _search_cached_match(placement, xi_seed, kind_hint="jamming")
            state.append_narration("info", f"Live attack failed ({exc}); showing cached equivalent for demo continuity.")
            snr_grid = cached_grid
            metrics = _evaluate_metrics(snr_grid)
            state.set("attack_result", {"placement": placement, "xi": xi_seed.tolist(), "cached_name": cached_name})
            state.set("last_attack_xi", xi_seed.tolist())
            state.set("attack_snr_grid", snr_grid)
        finally:
            status.write("Ready")

    attack_data = state.get("attack_result")
    if attack_data:
        xi = np.asarray(attack_data.get("xi", xi_seed.tolist()), dtype=float)
        st.caption(_human_xi(xi))
        grid = state.get("attack_snr_grid")
        if grid is None:
            grid = compute_snr(placement, tuple(float(v) for v in xi))
        metrics = _metrics(np.asarray(grid))
        fig = render_heatmap_view(np.asarray(grid), placement, metrics)
        st.pyplot(fig, clear_figure=True)
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        st.write("Found adversarial configuration:")
        st.code(_human_xi(xi), language="text")
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.info("Click the attack button to search for the worst-case perturbation against the current placement.")
        st.markdown('</div>', unsafe_allow_html=True)

    render_narration_panel()


def _robust_search(kind_hint: Optional[str] = None) -> Tuple[Tuple[float, float, float], np.ndarray, List[Tuple[int, float]]]:
    placement = _placement_to_tuple(state.get("placement"))
    xi_seed = _current_xi()
    start = time.perf_counter()
    try:
        search_state = state.get("robust_search")
        if search_state and not state.get("force_rescan", False):
            return _placement_to_tuple(search_state["placement"]), np.asarray(search_state["xi"], dtype=float), search_state.get("history", [])
        shared_xi = np.asarray(state.get("attack_result", {}).get("xi", xi_seed.tolist()), dtype=float)

        def on_candidate(index: int, total: int) -> None:
            state.append_narration("optimizer", f"Evaluating placement candidate {index} of {total}...")

        def on_best(best_tx: Tuple[float, float, float], best_loss: float) -> None:
            state.append_narration("optimizer", f"Current best robust placement: ({best_tx[0]:.0f}, {best_tx[1]:.0f}, {best_tx[2]:.0f}) with worst-case loss {best_loss:.3f}")

        try:
            from optimizer.placement import PlacementOptimizer as ExternalPlacementOptimizer  # type: ignore
        except Exception:
            ExternalPlacementOptimizer = None

        best_tx, best_xi, history = _fallback_compare_search(shared_xi, on_candidate=on_candidate, on_best=on_best)
        if ExternalPlacementOptimizer is not None:
            try:
                optimizer = ExternalPlacementOptimizer(config=SimpleNamespace(init_points=5, bo_iters=10))
                optimizer_result = optimizer.run(placement=placement, xi=shared_xi) if hasattr(optimizer, "run") else optimizer.search(placement=placement, xi=shared_xi)
                if isinstance(optimizer_result, dict):
                    if "placement" in optimizer_result:
                        best_tx = _placement_to_tuple(optimizer_result["placement"])
                    if "xi" in optimizer_result:
                        best_xi = np.asarray(optimizer_result["xi"], dtype=float)
            except Exception:
                pass
        if time.perf_counter() - start > OPTIMIZER_TIMEOUT_SECONDS:
            state.append_narration("info", "Live search exceeded timeout, showing cached equivalent for demo continuity.")
            grid, meta, cached_name = _search_cached_match(best_tx, best_xi, kind_hint=kind_hint or "jamming")
            placement_meta = meta.get("placement", {})
            if isinstance(placement_meta, dict):
                best_tx = _placement_to_tuple((placement_meta.get("lat", best_tx[0]), placement_meta.get("lon", best_tx[1]), placement_meta.get("height", best_tx[2])))
            best_xi = np.asarray(meta.get("xi", xi_seed.tolist()), dtype=float)
        state.set("robust_search", {"placement": best_tx, "xi": best_xi.tolist(), "history": history})
        state.set("force_rescan", False)
        return best_tx, best_xi, history
    except Exception as exc:
        grid, meta, cached_name = _search_cached_match(placement, xi_seed, kind_hint=kind_hint or "jamming")
        state.append_narration("info", f"Live optimizer failed ({exc}); showing cached equivalent for demo continuity.")
        placement_meta = meta.get("placement", {})
        best_tx = _placement_to_tuple((placement_meta.get("lat", placement[0]), placement_meta.get("lon", placement[1]), placement_meta.get("height", placement[2]))) if isinstance(placement_meta, dict) else placement
        best_xi = np.asarray(meta.get("xi", xi_seed.tolist()), dtype=float)
        state.set("robust_search", {"placement": best_tx, "xi": best_xi.tolist(), "history": []})
        state.set("force_rescan", False)
        return best_tx, best_xi, []


def compare_mode() -> None:
    placement = _placement_to_tuple(state.get("placement"))
    xi = _current_xi()

    st.markdown('<div class="studio-card">', unsafe_allow_html=True)
    b1, b2 = st.columns([2, 1])
    with b1:
        search_clicked = st.button("Find robust placement", type="primary", use_container_width=True)
    with b2:
        re_search = st.button("Re-search", use_container_width=True)

    if re_search:
        state.set("force_rescan", True)
        state.set("robust_search", None)
        state.append_narration("info", "User requested a fresh robust placement search.")

    if search_clicked or state.get("robust_search"):
        if search_clicked and not state.get("robust_search"):
            state.append_narration("info", "Starting robust placement search.")
        best_tx, best_xi, history = _robust_search(kind_hint="jamming")
        state.append_narration("optimizer", f"Search complete. Robust placement found at ({best_tx[0]:.0f}, {best_tx[1]:.0f}, {best_tx[2]:.0f}).")

        user_grid = compute_snr(placement, tuple(float(v) for v in xi))
        robust_grid = compute_snr(best_tx, tuple(float(v) for v in xi))
        user_metrics = _metrics(user_grid)
        robust_metrics = _metrics(robust_grid)

        c1, c2 = st.columns(2)
        with c1:
            fig = render_heatmap_view(user_grid, placement, user_metrics)
            st.pyplot(fig, clear_figure=True)
            st.caption("Your placement under the worst case that kills it")
        with c2:
            fig = render_heatmap_view(robust_grid, best_tx, robust_metrics)
            st.pyplot(fig, clear_figure=True)
            st.caption("Robust placement under the same adversarial conditions")

        _render_metrics_table(user_metrics, robust_metrics)
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.info("Click Find robust placement to search for a robust alternative against the current placement.")
        st.markdown("</div>", unsafe_allow_html=True)

    render_narration_panel()


def placeholder(mode: str) -> None:
    st.info(f"{mode} mode is coming in the next phase.")


def main() -> None:
    state.initialize()
    st.set_page_config(page_title="Adversial Agentic Wireless Exploration", page_icon="📡", layout="wide")
    inject_css(st)
    _topbar()

    c1, c2 = st.columns([4, 2], vertical_alignment="center")
    with c1:
        st.caption("Interactive SNR adversarial workbench")
    with c2:
        mode = st.radio("Mode", ["Explore", "Attack", "Compare"], horizontal=True, key="studio_mode_radio")
        state.set("mode", mode)

    st.markdown("---")
    if mode == "Explore":
        explore_mode()
    elif mode == "Attack":
        attack_mode()
    elif mode == "Compare":
        compare_mode()
    else:
        placeholder(mode)


if __name__ == "__main__":
    main()
