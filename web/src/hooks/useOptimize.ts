import { useMutation } from "@tanstack/react-query";
import { optimize } from "../api/endpoints";
import type { OptimizeRequest } from "../types/models";

export function useOptimize() {
  return useMutation({
    mutationFn: (payload: OptimizeRequest) => optimize(payload),
  });
}
