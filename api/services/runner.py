from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from api.models import AttackResponse, EvaluateResponse, Perturbation, Placement, Scenario


ROOT = Path(__file__).resolve().parents[2]
STUDIO_CACHE = ROOT / "studio" / "cached"
DEFAULT_GRID_W = 20
DEFAULT_GRID_H = 20


try:
    import yaml  # type: ignore
except Exception:
    yaml = None

try:
    from wireless_stress_test.simulation.environment import WirelessEnvironment as WSTEnvironment  # type: ignore
except Exception:
    WSTEnvironment = None

try:
    from wireless_stress_test.agent.trainer import AdversarialTrainer as WSTAdversarialTrainer  # type: ignore
except Exception:
    WSTAdversarialTrainer = None

try:
    from wireless_stress_test.optimizer.placement import PlacementOptimizer as WSTPlacementOptimizer  # type: ignore
except Exception:
    WSTPlacementOptimizer = None

try:
    from demo import DemoConfig, snr_map as demo_snr_map  # type: ignore
except Exception:
    DemoConfig = None
    demo_snr_map = None


def _load_config() -> Dict[str, Any]:
    candidates = [
        ROOT / "wireless_stress_test" / "config.yaml",
        ROOT / "config.yaml",
    ]
    for config_path in candidates:
        if config_path.exists() and yaml is not None:
            try:
                with config_path.open("r", encoding="utf-8") as handle:
                    return dict(yaml.safe_load(handle) or {})
            except Exception:
                continue
    return {
        "grid_resolution": [DEFAULT_GRID_W, DEFAULT_GRID_H],
        "lat_min": 0.0,
        "lat_max": float(DEFAULT_GRID_W - 1),
        "lon_min": 0.0,
        "lon_max": float(DEFAULT_GRID_H - 1),
    }


_CONFIG = _load_config()


def _grid_shape() -> Tuple[int, int]:
    resolution = _CONFIG.get("grid_resolution", [DEFAULT_GRID_W, DEFAULT_GRID_H])
    if isinstance(resolution, (list, tuple)) and len(resolution) >= 2:
        return int(resolution[0]), int(resolution[1])
    return DEFAULT_GRID_W, DEFAULT_GRID_H


def grid_to_latlon(x: int, y: int) -> Tuple[float, float]:
    grid_w, grid_h = _grid_shape()
    lat_min = float(_CONFIG.get("lat_min", 0.0))
    lat_max = float(_CONFIG.get("lat_max", grid_w - 1))
    lon_min = float(_CONFIG.get("lon_min", 0.0))
    lon_max = float(_CONFIG.get("lon_max", grid_h - 1))

    lat = lat_min + (x / max(grid_w - 1, 1)) * (lat_max - lat_min)
    lon = lon_min + (y / max(grid_h - 1, 1)) * (lon_max - lon_min)
    return float(lat), float(lon)


def latlon_to_grid(lat: float, lon: float) -> Tuple[int, int]:
    grid_w, grid_h = _grid_shape()
    lat_min = float(_CONFIG.get("lat_min", 0.0))
    lat_max = float(_CONFIG.get("lat_max", grid_w - 1))
    lon_min = float(_CONFIG.get("lon_min", 0.0))
    lon_max = float(_CONFIG.get("lon_max", grid_h - 1))

    x = int(round((lat - lat_min) / max(lat_max - lat_min, 1e-9) * max(grid_w - 1, 1)))
    y = int(round((lon - lon_min) / max(lon_max - lon_min, 1e-9) * max(grid_h - 1, 1)))
    return int(np.clip(x, 0, grid_w - 1)), int(np.clip(y, 0, grid_h - 1))


def _perturbation_to_array(perturbation: Perturbation) -> np.ndarray:
    return np.array(
        [
            perturbation.n_interferers,
            perturbation.burst_probability,
            perturbation.interference_power_dbm,
            perturbation.kp_index,
            perturbation.uav_altitude_m,
            perturbation.uav_drift_m,
            perturbation.surface_reflectivity,
            perturbation.occlusion_density,
        ],
        dtype=float,
    )


def _array_to_perturbation(values: np.ndarray) -> Perturbation:
    values = np.asarray(values, dtype=float)
    if values.size < 8:
        values = np.pad(values, (0, 8 - values.size))
    return Perturbation(
        n_interferers=int(np.clip(round(values[0]), 0, 5)),
        burst_probability=float(np.clip(values[1], 0.0, 0.8)),
        interference_power_dbm=float(np.clip(values[2], 0.0, 20.0)),
        kp_index=float(np.clip(values[3], 0.0, 9.0)),
        uav_altitude_m=float(np.clip(values[4], 20.0, 200.0)),
        uav_drift_m=float(np.clip(values[5], 0.0, 30.0)),
        surface_reflectivity=float(np.clip(values[6], 0.1, 0.95)),
        occlusion_density=float(np.clip(values[7], 0.0, 0.9)),
    )


def _legacy_xi_for_demo(placement: Placement, perturbation: Perturbation) -> np.ndarray:
    x = float(placement.x)
    y = float(placement.y)
    n = float(perturbation.n_interferers)
    burst = float(perturbation.burst_probability)
    power = float(perturbation.interference_power_dbm)
    kp = float(perturbation.kp_index)
    alt = float(perturbation.uav_altitude_m)
    drift = float(perturbation.uav_drift_m)
    reflect = float(perturbation.surface_reflectivity)
    occ = float(perturbation.occlusion_density)

    atk_x = np.clip(x + drift * np.cos(0.6 + 0.3 * n), 0, _grid_shape()[0] - 1)
    atk_y = np.clip(y + drift * np.sin(0.4 + 0.2 * kp), 0, _grid_shape()[1] - 1)
    atk_r = np.clip(1.1 + alt / 95.0 + occ * 1.8, 1.0, 6.0)
    atk_depth = np.clip(
        4.0 + power * 0.45 + burst * 7.0 + n * 1.2 + (1.0 - reflect) * 4.0 + occ * 5.5,
        4.0,
        14.0,
    )
    return np.array([atk_x, atk_y, atk_r, atk_depth], dtype=float)


def _compute_grid(placement: Placement, perturbation: Perturbation) -> np.ndarray:
    if WSTEnvironment is not None:
        try:
            env = WSTEnvironment()  # type: ignore[call-arg]
            lat, lon = grid_to_latlon(placement.x, placement.y)
            deployment = {"lat": lat, "lon": lon, "height_m": placement.height_m}
            xi = _perturbation_to_array(perturbation)
            result = env.evaluate(deployment, xi)
            grid = np.asarray(result)
            if grid.ndim == 2:
                return grid
        except Exception:
            pass

    if demo_snr_map is not None and DemoConfig is not None:
        cfg = DemoConfig()
        return np.asarray(demo_snr_map(cfg, (float(placement.x), float(placement.y)), _legacy_xi_for_demo(placement, perturbation)))

    grid_w, grid_h = _grid_shape()
    x = np.linspace(0, grid_w - 1, grid_w)
    y = np.linspace(0, grid_h - 1, grid_h)
    xg, yg = np.meshgrid(x, y)
    d = np.sqrt((xg - placement.x) ** 2 + (yg - placement.y) ** 2) + 1.0
    base = 30.0 - 22.0 * np.log10(d)
    xi = _legacy_xi_for_demo(placement, perturbation)
    dist = np.sqrt((xg - xi[0]) ** 2 + (yg - xi[1]) ** 2)
    attack = xi[3] * np.exp(-0.5 * (dist / max(1e-3, xi[2])) ** 2)
    fading = 1.3 * np.sin(xg / 3.1) + 1.1 * np.cos(yg / 2.7)
    return base - attack + fading


def _evaluate_grid(grid: np.ndarray) -> Dict[str, Any]:
    pout = float(np.mean(grid < 5.0))
    snr_5 = float(np.percentile(grid, 5))
    tau_99 = float(np.percentile(grid, 99))
    worst_case_loss = float(max(0.0, 5.0 - snr_5) / 3.5 + pout)
    return {
        "snr_grid": np.asarray(grid, dtype=float).tolist(),
        "p_out": pout,
        "snr_5": snr_5,
        "tau_99": tau_99,
        "worst_case_loss": worst_case_loss,
    }


def evaluate(placement: Placement, perturbation: Perturbation) -> Dict[str, Any]:
    grid = _compute_grid(placement, perturbation)
    return _evaluate_grid(grid)


def _cache_fallback_for_attack(placement: Placement) -> Tuple[Dict[str, Any], Perturbation]:
    category = "center" if abs(placement.x - 10) + abs(placement.y - 10) <= 6 else "corner"
    name = f"{category}_jamming"
    json_path = STUDIO_CACHE / f"{name}.json"
    npy_path = STUDIO_CACHE / f"{name}.npy"
    if not json_path.exists() or not npy_path.exists():
        name = "center_nominal"
        json_path = STUDIO_CACHE / f"{name}.json"
        npy_path = STUDIO_CACHE / f"{name}.npy"

    with json_path.open("r", encoding="utf-8") as handle:
        metadata = json.load(handle)
    grid = np.load(npy_path, allow_pickle=False)
    eval_data = _evaluate_grid(grid)
    xi_meta = metadata.get("xi", {})
    perturbation = Perturbation(
        n_interferers=int(xi_meta.get("interferers", 0)),
        burst_probability=0.6 if "jamming" in name else 0.0,
        interference_power_dbm=float(xi_meta.get("interference_power", 0.0)),
        kp_index=float(xi_meta.get("kp_index", 0.0)),
        uav_altitude_m=60.0,
        uav_drift_m=14.0,
        surface_reflectivity=0.45,
        occlusion_density=float(xi_meta.get("occlusion_density", 0.0)),
    )
    return eval_data, perturbation


def run_attack(
    placement: Placement,
    generations: int = 20,
    population: int = 6,
    timeout_seconds: float = 30.0,
    on_generation: Optional[Callable[[int, float, Perturbation], None]] = None,
) -> Dict[str, Any]:
    start = time.perf_counter()
    seed = int(placement.x * 31 + placement.y * 17 + int(placement.height_m))
    rng = np.random.default_rng(seed)
    best_perturbation = Perturbation(
        n_interferers=0,
        burst_probability=0.0,
        interference_power_dbm=0.0,
        kp_index=0.0,
        uav_altitude_m=50.0,
        uav_drift_m=0.0,
        surface_reflectivity=0.3,
        occlusion_density=0.0,
    )

    if WSTAdversarialTrainer is not None:
        try:
            trainer = WSTAdversarialTrainer(config={"generations": generations, "population": population})  # type: ignore[call-arg]
            if hasattr(trainer, "run"):
                result = trainer.run(placement=placement.model_dump(), generations=generations, population=population)
            else:
                result = trainer.search(placement=placement.model_dump(), generations=generations, population=population)
            if isinstance(result, dict) and "found_perturbation" in result:
                best_perturbation = Perturbation.model_validate(result["found_perturbation"])
        except Exception:
            pass

    best_loss = -1e18
    loss_history: List[float] = []
    generations_run = 0

    for gen in range(1, generations + 1):
        for _ in range(population):
            candidate = Perturbation(
                n_interferers=int(rng.integers(0, 6)),
                burst_probability=float(rng.uniform(0, 0.8)),
                interference_power_dbm=float(rng.uniform(0, 20)),
                kp_index=float(rng.uniform(0, 9)),
                uav_altitude_m=float(rng.uniform(20, 200)),
                uav_drift_m=float(rng.uniform(0, 30)),
                surface_reflectivity=float(rng.uniform(0.1, 0.95)),
                occlusion_density=float(rng.uniform(0, 0.9)),
            )
            eval_data = evaluate(placement, candidate)
            loss = float(eval_data["worst_case_loss"])
            if loss > best_loss:
                best_loss = loss
                best_perturbation = candidate

        generations_run = gen
        loss_history.append(float(best_loss))
        if on_generation is not None:
            on_generation(gen, float(best_loss), best_perturbation)

        if (time.perf_counter() - start) > timeout_seconds:
            fallback_eval, fallback_perturbation = _cache_fallback_for_attack(placement)
            return {
                **fallback_eval,
                "found_perturbation": fallback_perturbation.model_dump(),
                "generations_run": generations_run,
                "loss_history": loss_history,
            }

    final_eval = evaluate(placement, best_perturbation)
    return {
        **final_eval,
        "found_perturbation": best_perturbation.model_dump(),
        "generations_run": generations_run,
        "loss_history": loss_history,
    }


def _candidate_placement(index: int, rng: np.random.Generator, height_m: float) -> Placement:
    if index == 0:
        return Placement(x=10, y=10, height_m=height_m)
    grid_w, grid_h = _grid_shape()
    return Placement(
        x=int(rng.integers(0, grid_w)),
        y=int(rng.integers(0, grid_h)),
        height_m=float(np.clip(height_m + rng.uniform(-10.0, 10.0), 15.0, 120.0)),
    )


def run_optimize(
    n_init: int = 5,
    n_iterations: int = 10,
    timeout_seconds: float = 60.0,
    on_candidate: Optional[Callable[[int, Placement, float], None]] = None,
) -> Dict[str, Any]:
    start = time.perf_counter()
    total = int(n_init + n_iterations)
    rng = np.random.default_rng(11)
    default_height = 30.0

    best_placement = Placement(x=10, y=10, height_m=default_height)
    best_eval = evaluate(
        best_placement,
        Perturbation(
            n_interferers=3,
            burst_probability=0.5,
            interference_power_dbm=14.0,
            kp_index=6.0,
            uav_altitude_m=60.0,
            uav_drift_m=15.0,
            surface_reflectivity=0.35,
            occlusion_density=0.2,
        ),
    )
    best_loss = float(best_eval["worst_case_loss"])

    if WSTPlacementOptimizer is not None:
        try:
            optimizer = WSTPlacementOptimizer(config={"n_init": n_init, "n_iterations": n_iterations})  # type: ignore[call-arg]
            maybe = optimizer.run(n_init=n_init, n_iterations=n_iterations) if hasattr(optimizer, "run") else optimizer.search(n_init=n_init, n_iterations=n_iterations)
            if isinstance(maybe, dict) and "robust_placement" in maybe:
                best_placement = Placement.model_validate(maybe["robust_placement"])
        except Exception:
            pass

    candidates_tried = 0
    stress_perturbation = Perturbation(
        n_interferers=4,
        burst_probability=0.6,
        interference_power_dbm=16.0,
        kp_index=7.0,
        uav_altitude_m=70.0,
        uav_drift_m=16.0,
        surface_reflectivity=0.3,
        occlusion_density=0.3,
    )

    for idx in range(total):
        placement = _candidate_placement(idx, rng, default_height)
        evaluation = evaluate(placement, stress_perturbation)
        loss = float(evaluation["worst_case_loss"])
        candidates_tried += 1
        if on_candidate is not None:
            on_candidate(candidates_tried, placement, loss)
        if loss < best_loss:
            best_loss = loss
            best_placement = placement
            best_eval = evaluation

        if (time.perf_counter() - start) > timeout_seconds:
            fallback_eval, _ = _cache_fallback_for_attack(best_placement)
            return {
                "robust_placement": best_placement.model_dump(),
                "robust_evaluation": fallback_eval,
                "candidates_tried": candidates_tried,
            }

    return {
        "robust_placement": best_placement.model_dump(),
        "robust_evaluation": best_eval,
        "candidates_tried": candidates_tried,
    }


def _metadata_to_placement(data: Dict[str, Any]) -> Placement:
    placement = data.get("placement", {})
    if isinstance(placement, dict):
        lat = float(placement.get("lat", 10.0))
        lon = float(placement.get("lon", 10.0))
        height = float(placement.get("height", 30.0))
        x, y = latlon_to_grid(lat, lon)
        return Placement(x=x, y=y, height_m=height)
    return Placement(x=10, y=10, height_m=30.0)


def _metadata_to_perturbation(data: Dict[str, Any]) -> Perturbation:
    xi = data.get("xi", {})
    return Perturbation(
        n_interferers=int(np.clip(int(xi.get("interferers", 0)), 0, 5)),
        burst_probability=float(np.clip(float(xi.get("burst_probability", 0.0)), 0.0, 0.8)),
        interference_power_dbm=float(np.clip(float(xi.get("interference_power", 0.0)), 0.0, 20.0)),
        kp_index=float(np.clip(float(xi.get("kp_index", 0.0)), 0.0, 9.0)),
        uav_altitude_m=float(np.clip(float(xi.get("uav_altitude_m", 50.0)), 20.0, 200.0)),
        uav_drift_m=float(np.clip(float(xi.get("uav_drift_m", 0.0)), 0.0, 30.0)),
        surface_reflectivity=float(np.clip(float(xi.get("surface_reflectivity", 0.3)), 0.1, 0.95)),
        occlusion_density=float(np.clip(float(xi.get("occlusion_density", 0.0)), 0.0, 0.9)),
    )


def _category_from_name(name: str) -> str:
    lower = name.lower()
    if "jamming" in lower:
        return "jamming"
    if "storm" in lower or "geomagnetic" in lower:
        return "storm"
    if "occlusion" in lower:
        return "occlusion"
    return "nominal"


def load_cached_scenarios() -> List[Dict[str, Any]]:
    if not STUDIO_CACHE.exists():
        return []

    scenarios: List[Dict[str, Any]] = []
    for json_path in sorted(STUDIO_CACHE.glob("*.json")):
        npy_path = STUDIO_CACHE / f"{json_path.stem}.npy"
        if not npy_path.exists():
            continue
        with json_path.open("r", encoding="utf-8") as handle:
            metadata = json.load(handle)
        grid = np.load(npy_path, allow_pickle=False)

        evaluation = {
            "snr_grid": grid.astype(float).tolist(),
            "p_out": float(metadata.get("P_out", np.mean(grid < 5.0))),
            "snr_5": float(metadata.get("SNR_5", np.percentile(grid, 5))),
            "tau_99": float(metadata.get("tau_99", np.percentile(grid, 99))),
            "worst_case_loss": float(max(0.0, 5.0 - float(metadata.get("SNR_5", np.percentile(grid, 5)))) / 3.5 + float(metadata.get("P_out", np.mean(grid < 5.0)))),
        }
        scenarios.append(
            {
                "name": json_path.stem,
                "description": str(metadata.get("description", json_path.stem)),
                "placement": _metadata_to_placement(metadata).model_dump(),
                "perturbation": _metadata_to_perturbation(metadata).model_dump(),
                "evaluation": evaluation,
                "category": _category_from_name(json_path.stem),
            }
        )
    return scenarios


def load_cached_scenario(name: str) -> Dict[str, Any]:
    for scenario in load_cached_scenarios():
        if scenario["name"] == name:
            return scenario
    raise FileNotFoundError(f"Scenario '{name}' not found")


def cached_scenario_count() -> int:
    return len(load_cached_scenarios())
