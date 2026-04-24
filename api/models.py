from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class Placement(BaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    height_m: float = Field(ge=15.0, le=120.0)


class Perturbation(BaseModel):
    n_interferers: int = Field(ge=0, le=5)
    burst_probability: float = Field(ge=0.0, le=0.8)
    interference_power_dbm: float = Field(ge=0.0, le=20.0)
    kp_index: float = Field(ge=0.0, le=9.0)
    uav_altitude_m: float = Field(ge=20.0, le=200.0)
    uav_drift_m: float = Field(ge=0.0, le=30.0)
    surface_reflectivity: float = Field(ge=0.1, le=0.95)
    occlusion_density: float = Field(ge=0.0, le=0.9)


class EvaluateRequest(BaseModel):
    placement: Placement
    perturbation: Perturbation


class EvaluateResponse(BaseModel):
    snr_grid: List[List[float]]
    p_out: float
    snr_5: float
    tau_99: float
    worst_case_loss: float


class AttackRequest(BaseModel):
    placement: Placement
    generations: int = Field(default=20, ge=1, le=200)
    population: int = Field(default=6, ge=2, le=64)


class AttackResponse(BaseModel):
    snr_grid: List[List[float]]
    p_out: float
    snr_5: float
    tau_99: float
    worst_case_loss: float
    found_perturbation: Perturbation
    generations_run: int
    loss_history: List[float]


class OptimizeRequest(BaseModel):
    n_init: int = Field(default=5, ge=1, le=50)
    n_iterations: int = Field(default=10, ge=1, le=200)


class OptimizeResponse(BaseModel):
    robust_placement: Placement
    robust_evaluation: EvaluateResponse
    candidates_tried: int


class Scenario(BaseModel):
    name: str
    description: str
    placement: Placement
    perturbation: Perturbation
    evaluation: EvaluateResponse
    category: Literal["nominal", "jamming", "storm", "occlusion"]
