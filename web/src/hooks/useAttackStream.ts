import { useCallback, useMemo, useRef, useState } from "react";
import type { AttackResponse, Perturbation, Placement } from "../types/models";

interface AttackGenerationMessage {
  type: "generation";
  gen: number;
  best_loss: number;
  current_best_xi: Perturbation;
}

interface AttackCompleteMessage {
  type: "complete";
  result: AttackResponse;
}

interface AttackErrorMessage {
  type: "error";
  message: string;
}

type AttackWsMessage = AttackGenerationMessage | AttackCompleteMessage | AttackErrorMessage;

interface StartAttackPayload {
  placement: Placement;
  generations?: number;
  population?: number;
}

interface AttackStreamHandlers {
  onGeneration?: (message: AttackGenerationMessage) => void;
  onComplete?: (result: AttackResponse) => void;
  onError?: (message: string) => void;
}

export function useAttackStream() {
  const wsRef = useRef<WebSocket | null>(null);
  const [isRunning, setIsRunning] = useState(false);

  const close = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsRunning(false);
  }, []);

  const start = useCallback(
    (payload: StartAttackPayload, handlers: AttackStreamHandlers = {}) => {
      close();

      const base = import.meta.env.VITE_API_BASE ?? "http://localhost:8000";
      const wsBase = base.replace(/^http/, "ws").replace(/\/$/, "");
      const ws = new WebSocket(`${wsBase}/api/ws/attack`);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsRunning(true);
        ws.send(
          JSON.stringify({
            placement: payload.placement,
            generations: payload.generations ?? 20,
            population: payload.population ?? 6,
          }),
        );
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data) as AttackWsMessage;
          if (data.type === "generation") {
            handlers.onGeneration?.(data);
            return;
          }
          if (data.type === "complete") {
            handlers.onComplete?.(data.result);
            close();
            return;
          }
          if (data.type === "error") {
            handlers.onError?.(data.message);
            close();
          }
        } catch {
          handlers.onError?.("Malformed WebSocket message.");
          close();
        }
      };

      ws.onerror = () => {
        handlers.onError?.("WebSocket connection failed.");
        close();
      };

      ws.onclose = () => {
        setIsRunning(false);
      };
    },
    [close],
  );

  return useMemo(
    () => ({
      isRunning,
      start,
      close,
    }),
    [close, isRunning, start],
  );
}
