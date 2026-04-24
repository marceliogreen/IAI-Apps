import { useQuery } from "@tanstack/react-query";
import { evaluate } from "../api/endpoints";
import type { Perturbation, Placement } from "../types/models";

interface UseEvaluateParams {
  placement: Placement;
  perturbation: Perturbation;
}

export function useEvaluate({ placement, perturbation }: UseEvaluateParams) {
  return useQuery({
    queryKey: ["evaluate", placement, perturbation],
    queryFn: () => evaluate({ placement, perturbation }),
    staleTime: 15_000,
    gcTime: 60_000,
  });
}
