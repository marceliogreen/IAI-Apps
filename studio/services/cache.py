from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np


STUDIO_ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = STUDIO_ROOT / "cached"


def _scenario_name(name: str) -> str:
    safe = Path(name).name.strip()
    if not safe:
        raise ValueError("scenario name must not be empty")
    return safe.removesuffix(".npy").removesuffix(".json")


def _paths(name: str) -> Tuple[Path, Path]:
    scenario = _scenario_name(name)
    return CACHE_DIR / f"{scenario}.npy", CACHE_DIR / f"{scenario}.json"


def save_scenario(name: str, snr_grid: np.ndarray, metadata_dict: Dict[str, Any]) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    scenario = _scenario_name(name)
    npy_path, json_path = _paths(scenario)

    grid = np.asarray(snr_grid)
    metadata = dict(metadata_dict)
    metadata.setdefault("scenario_name", scenario)
    metadata["grid_shape"] = list(grid.shape)

    np.save(npy_path, grid)
    with json_path.open("w", encoding="utf-8") as handle:
        json.dump(metadata, handle, indent=2, sort_keys=True)


def load_scenario(name: str) -> Tuple[np.ndarray, Dict[str, Any]]:
    npy_path, json_path = _paths(name)
    grid = np.load(npy_path, allow_pickle=False)
    with json_path.open("r", encoding="utf-8") as handle:
        metadata = json.load(handle)
    return grid, metadata
