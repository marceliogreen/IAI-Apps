import { apiClient } from "./client";
import type {
  AttackRequest,
  AttackResponse,
  EvaluateRequest,
  EvaluateResponse,
  OptimizeRequest,
  OptimizeResponse,
  Scenario,
} from "../types/models";

export async function evaluate(payload: EvaluateRequest): Promise<EvaluateResponse> {
  const response = await apiClient.post<EvaluateResponse>("/api/evaluate", payload);
  return response.data;
}

export async function attack(payload: AttackRequest): Promise<AttackResponse> {
  const response = await apiClient.post<AttackResponse>("/api/attack", payload);
  return response.data;
}

export async function optimize(payload: OptimizeRequest): Promise<OptimizeResponse> {
  const response = await apiClient.post<OptimizeResponse>("/api/optimize", payload);
  return response.data;
}

export async function listScenarios(): Promise<Scenario[]> {
  const response = await apiClient.get<Scenario[]>("/api/scenarios");
  return response.data;
}
