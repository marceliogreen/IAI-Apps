import { useMutation, useQueryClient } from "@tanstack/react-query";
import { attack } from "../api/endpoints";
import type { AttackRequest } from "../types/models";

export function useAttack() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: AttackRequest) => attack(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["evaluate"] });
    },
  });
}
