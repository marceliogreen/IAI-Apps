export type Mode = "explore" | "attack" | "compare";

export interface Placement {
  x: number;
  y: number;
  height_m: number;
}

export interface Perturbation {
  n_interferers: number;
  burst_probability: number;
  interference_power_dbm: number;
  kp_index: number;
  uav_altitude_m: number;
  uav_drift_m: number;
  surface_reflectivity: number;
  occlusion_density: number;
}

export interface EvaluateRequest {
  placement: Placement;
  perturbation: Perturbation;
}

export interface EvaluateResponse {
  snr_grid: number[][];
  p_out: number;
  snr_5: number;
  tau_99: number;
  worst_case_loss: number;
}

export interface AttackRequest {
  placement: Placement;
  generations: number;
  population: number;
}

export interface AttackResponse extends EvaluateResponse {
  found_perturbation: Perturbation;
  generations_run: number;
  loss_history: number[];
}

export interface OptimizeRequest {
  n_init: number;
  n_iterations: number;
}

export interface OptimizeResponse {
  robust_placement: Placement;
  robust_evaluation: EvaluateResponse;
  candidates_tried: number;
}

export type ScenarioCategory = "nominal" | "jamming" | "storm" | "occlusion";

export interface Scenario {
  name: string;
  description: string;
  placement: Placement;
  perturbation: Perturbation;
  evaluation: EvaluateResponse;
  category: ScenarioCategory;
}

export interface NarrationEntry {
  id: string;
  ts: number;
  level: "info" | "success" | "warning";
  source: "agent" | "sim" | "optimizer";
  message: string;
}
