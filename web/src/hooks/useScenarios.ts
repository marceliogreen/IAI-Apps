import { useQuery } from "@tanstack/react-query";
import { listScenarios } from "../api/endpoints";

export function useScenarios() {
  return useQuery({
    queryKey: ["scenarios"],
    queryFn: listScenarios,
    staleTime: 120_000,
  });
}
