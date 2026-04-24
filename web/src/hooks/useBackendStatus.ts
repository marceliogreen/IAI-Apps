import { useQuery } from "@tanstack/react-query";
import { apiClient } from "../api/client";

export function useBackendStatus() {
  const query = useQuery({
    queryKey: ["backend-status"],
    queryFn: async () => {
      const response = await apiClient.get<{ status: string }>("/api/health");
      return response.data.status === "ok";
    },
    retry: 0,
    staleTime: 15_000,
  });

  return {
    ...query,
    available: query.data === true,
  };
}
