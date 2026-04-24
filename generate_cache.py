from __future__ import annotations

import argparse
import datetime as dt
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from studio.services import cache

try:
    from simulation.environment import WirelessEnvironment as ExternalWirelessEnvironment  # type: ignore
except Exception:
    ExternalWirelessEnvironment = None

try:
    from optimizer.placement import PlacementOptimizer as ExternalPlacementOptimizer  # type: ignore
except Exception:
    ExternalPlacementOptimizer = None


GRID_W = 20
GRID_H = 20
HEIGHT = 18.0
CENTER_PLACEMENT = (9.5, 9.5, HEIGHT)
CORNER_PLACEMENT = (2.0, 2.0, HEIGHT)


@dataclass(frozen=True)
class ScenarioSpec:
    name: str
    placement_label: str
    description: str
    generation_method: str
    env_kind: str
    placement: Tuple[float, float, float]
    params: Dict[str, float]


def _timestamp() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _grid_xy(width: int = GRID_W, height: int = GRID_H) -> Tuple[np.ndarray, np.ndarray]:
    x = np.linspace(0.0, width - 1.0, width)
    y = np.linspace(0.0, height - 1.0, height)
    return np.meshgrid(x, y)


def _terrain_field() -> np.ndarray:
    xg, yg = _grid_xy()
    return 1.2 * np.sin(xg / 3.2) + 0.9 * np.cos(yg / 2.7) + 0.3 * np.sin((xg + yg) / 4.5)


def _distance_field(placement: Tuple[float, float, float]) -> np.ndarray:
    xg, yg = _grid_xy()
    lat, lon, height = placement
    dxy = np.sqrt((xg - lat) ** 2 + (yg - lon) ** 2)
    return np.sqrt(dxy ** 2 + (height / 12.0) ** 2) + 1.0


def _gaussian_field(center: Tuple[float, float], radius: float) -> np.ndarray:
    xg, yg = _grid_xy()
    cx, cy = center
    dist = np.sqrt((xg - cx) ** 2 + (yg - cy) ** 2)
    return np.exp(-0.5 * (dist / max(radius, 1e-3)) ** 2)


def _simulate_grid(placement: Tuple[float, float, float], params: Dict[str, float], env_kind: str) -> np.ndarray:
    xg, yg = _grid_xy()
    dist = _distance_field(placement)

    tx_power = params.get("tx_power_dbm", 31.0)
    path_loss = params.get("path_loss_coef", 21.5)
    base = tx_power - path_loss * np.log10(dist)

    terrain = _terrain_field()

    occlusion_density = params.get("occlusion_density", 0.0)
    occlusion = occlusion_density * (0.6 + 0.4 * _gaussian_field((6.0, 13.0), 2.0) + 0.7 * _gaussian_field((14.0, 7.0), 2.8))

    interference_power = params.get("interference_power", 0.0)
    interferers = int(params.get("interferers", 0))
    jamming = np.zeros_like(base)
    if interferers > 0 and interference_power > 0:
        centers = np.array(
            [
                [4.0, 4.0],
                [15.0, 5.0],
                [9.0, 14.0],
                [12.0, 11.0],
                [5.0, 15.0],
            ]
        )[:interferers]
        for index, (cx, cy) in enumerate(centers, start=1):
            jamming += (interference_power / 35.0) * (1.0 + 0.08 * index) * _gaussian_field((cx, cy), 2.0 + 0.25 * index)

    kp_index = params.get("kp_index", 0.0)
    storm = np.zeros_like(base)
    if kp_index > 0:
        storm = (0.35 * kp_index) * (0.5 + 0.5 * np.sin((xg + yg) / 5.0) ** 2)

    if env_kind == "urban_occlusion":
        occlusion += 2.0 * _gaussian_field((10.0, 9.0), 3.8)
    elif env_kind == "geomagnetic_storm":
        storm += 0.6 * kp_index * _gaussian_field((9.0, 9.0), 7.5)
    elif env_kind == "jamming":
        jamming += 0.45 * interference_power * _gaussian_field((10.0, 10.0), 5.0)

    fading = 1.1 * np.sin(xg / 3.1) + 0.8 * np.cos(yg / 2.9)
    snr = base + terrain + fading - occlusion - jamming - storm
    return snr.astype(np.float64)


def _metrics(grid: np.ndarray, threshold: float = 5.0) -> Dict[str, float]:
    return {
        "P_out": float(np.mean(grid < threshold)),
        "SNR_5": float(np.percentile(grid, 5)),
        "tau_99": float(np.percentile(grid, 99)),
    }


def _model_scenario(placement: Tuple[float, float, float], params: Dict[str, float], env_kind: str) -> np.ndarray:
    if ExternalWirelessEnvironment is None:
        return _simulate_grid(placement, params, env_kind)

    try:
        env = ExternalWirelessEnvironment()  # type: ignore[call-arg]
    except Exception:
        return _simulate_grid(placement, params, env_kind)

    for attr in ("snr_grid", "simulate_snr_grid", "simulate", "run"):
        method = getattr(env, attr, None)
        if callable(method):
            try:
                result = method(placement=placement, **params)
            except TypeError:
                try:
                    result = method(placement, **params)
                except Exception:
                    continue
            except Exception:
                continue
            array = np.asarray(result)
            if array.ndim == 2:
                return array
    return _simulate_grid(placement, params, env_kind)


def _scenario_metadata(
    spec: ScenarioSpec,
    grid: np.ndarray,
    baseline_p_out: Optional[float],
) -> Dict[str, Any]:
    metrics = _metrics(grid)
    fragility_delta = metrics["P_out"] - (baseline_p_out if baseline_p_out is not None else metrics["P_out"])
    return {
        "scenario_name": spec.name,
        "description": spec.description,
        "placement_label": spec.placement_label,
        "placement": {
            "lat": float(spec.placement[0]),
            "lon": float(spec.placement[1]),
            "height": float(spec.placement[2]),
        },
        "xi": {
            "interference_power": float(spec.params.get("interference_power", 0.0)),
            "interferers": int(spec.params.get("interferers", 0)),
            "kp_index": float(spec.params.get("kp_index", 0.0)),
            "occlusion_density": float(spec.params.get("occlusion_density", 0.0)),
        },
        "P_out": metrics["P_out"],
        "SNR_5": metrics["SNR_5"],
        "tau_99": metrics["tau_99"],
        "fragility_delta": float(fragility_delta),
        "timestamp": _timestamp(),
        "generation_method": spec.generation_method,
        "environment_kind": spec.env_kind,
    }


def _baseline_for_placement(spec: ScenarioSpec) -> float:
    grid = _model_scenario(spec.placement, {}, "nominal")
    return _metrics(grid)["P_out"]


def _maybe_external_placement_optimizer() -> Any:
    if ExternalPlacementOptimizer is None:
        return None
    try:
        return ExternalPlacementOptimizer()
    except Exception:
        return None


def _robust_placement() -> Tuple[float, float, float]:
    optimizer = _maybe_external_placement_optimizer()
    if optimizer is not None:
        for method_name in ("short_bo_run", "optimize", "run", "search"):
            method = getattr(optimizer, method_name, None)
            if not callable(method):
                continue
            try:
                result = method()
            except Exception:
                continue
            if isinstance(result, (list, tuple, np.ndarray)) and len(result) >= 2:
                lat = float(result[0])
                lon = float(result[1])
                height = float(result[2]) if len(result) > 2 else HEIGHT
                return (lat, lon, height)

    rng = np.random.default_rng(7)
    candidates = np.vstack(
        [
            np.array(CENTER_PLACEMENT, dtype=float),
            np.array((6.0, 6.0, HEIGHT), dtype=float),
            np.array((13.0, 13.0, HEIGHT), dtype=float),
            np.array((4.0, 14.0, HEIGHT), dtype=float),
            np.array((14.0, 4.0, HEIGHT), dtype=float),
        ]
    )
    extras = np.column_stack(
        [
            rng.uniform(2.0, 17.0, size=16),
            rng.uniform(2.0, 17.0, size=16),
            np.full(16, HEIGHT),
        ]
    )
    candidates = np.vstack([candidates, extras])

    worst_scores: List[float] = []
    for candidate in candidates:
        placements = tuple(float(v) for v in candidate)
        jamming = _metrics(_model_scenario(placements, {"interference_power": 30.0, "interferers": 5}, "jamming"))["P_out"]
        storm = _metrics(_model_scenario(placements, {"kp_index": 9.0}, "geomagnetic_storm"))["P_out"]
        nominal = _metrics(_model_scenario(placements, {}, "nominal"))["P_out"]
        worst_scores.append(max(jamming, storm, nominal))
    best = candidates[int(np.argmin(np.array(worst_scores)))]
    return float(best[0]), float(best[1]), float(best[2])


def _scenario_specs() -> List[ScenarioSpec]:
    robust = _robust_placement()
    return [
        ScenarioSpec(
            name="center_nominal",
            placement_label="center",
            description="Center placement under nominal conditions",
            generation_method="nominal",
            env_kind="nominal",
            placement=CENTER_PLACEMENT,
            params={},
        ),
        ScenarioSpec(
            name="center_jamming",
            placement_label="center",
            description="Center placement under jamming",
            generation_method="adversarial",
            env_kind="jamming",
            placement=CENTER_PLACEMENT,
            params={"interference_power": 35.0, "interferers": 5},
        ),
        ScenarioSpec(
            name="center_geomagnetic_storm",
            placement_label="center",
            description="Center placement under geomagnetic storm",
            generation_method="adversarial",
            env_kind="geomagnetic_storm",
            placement=CENTER_PLACEMENT,
            params={"kp_index": 9.0},
        ),
        ScenarioSpec(
            name="center_urban_occlusion",
            placement_label="center",
            description="Center placement under urban occlusion",
            generation_method="nominal",
            env_kind="urban_occlusion",
            placement=CENTER_PLACEMENT,
            params={"occlusion_density": 0.95},
        ),
        ScenarioSpec(
            name="corner_nominal",
            placement_label="corner",
            description="Corner placement under nominal conditions",
            generation_method="nominal",
            env_kind="nominal",
            placement=CORNER_PLACEMENT,
            params={},
        ),
        ScenarioSpec(
            name="corner_jamming",
            placement_label="corner",
            description="Corner placement under jamming",
            generation_method="adversarial",
            env_kind="jamming",
            placement=CORNER_PLACEMENT,
            params={"interference_power": 35.0, "interferers": 5},
        ),
        ScenarioSpec(
            name="robust_nominal",
            placement_label="robust",
            description="Robust placement under nominal conditions",
            generation_method="nominal",
            env_kind="nominal",
            placement=robust,
            params={},
        ),
        ScenarioSpec(
            name="robust_jamming",
            placement_label="robust",
            description="Robust placement under jamming",
            generation_method="adversarial",
            env_kind="jamming",
            placement=robust,
            params={"interference_power": 35.0, "interferers": 5},
        ),
        ScenarioSpec(
            name="robust_geomagnetic_storm",
            placement_label="robust",
            description="Robust placement under geomagnetic storm",
            generation_method="adversarial",
            env_kind="geomagnetic_storm",
            placement=robust,
            params={"kp_index": 9.0},
        ),
    ]


def generate(force: bool = False) -> None:
    cache.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    specs = _scenario_specs()

    reference_baselines = {
        "center": _baseline_for_placement(specs[0]),
        "corner": _baseline_for_placement(specs[4]),
        "robust": _baseline_for_placement(specs[6]),
    }

    total = len(specs)
    for index, spec in enumerate(specs, start=1):
        npy_path = cache.CACHE_DIR / f"{spec.name}.npy"
        json_path = cache.CACHE_DIR / f"{spec.name}.json"
        if not force and npy_path.exists() and json_path.exists():
            print(f"[{index}/{total}] {spec.name}: skipping existing cache")
            continue

        print(f"[{index}/{total}] {spec.name}: simulating {spec.description.lower()}")
        grid = _model_scenario(spec.placement, spec.params, spec.env_kind)
        metadata = _scenario_metadata(spec, grid, reference_baselines[spec.placement_label])
        cache.save_scenario(spec.name, grid, metadata)
        print(
            f"    saved {spec.name}.npy / {spec.name}.json | P_out={metadata['P_out']:.3f} | SNR_5={metadata['SNR_5']:.2f}"
        )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate Adversial Agentic Wireless Exploration cache")
    parser.add_argument("--force", action="store_true", help="regenerate all cached scenarios")
    args = parser.parse_args(argv)
    generate(force=bool(args.force))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
