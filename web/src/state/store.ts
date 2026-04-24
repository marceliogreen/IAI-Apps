import { create } from "zustand";
import { persist } from "zustand/middleware";
import type {
  AttackResponse,
  EvaluateResponse,
  Mode,
  NarrationEntry,
  Perturbation,
  Placement,
} from "../types/models";

type TourStep = 1 | 2 | 3 | 4;

interface AppState {
  placement: Placement;
  perturbation: Perturbation;
  mode: Mode;
  tourCompleted: boolean;
  tourStep: TourStep;
  tourPlacement: Placement;
  nominalEvaluation: EvaluateResponse | null;
  attackEvaluation: AttackResponse | null;
  narrationLog: NarrationEntry[];
  setPlacement: (placement: Placement) => void;
  setPerturbation: (perturbation: Perturbation) => void;
  setMode: (mode: Mode) => void;
  addNarration: (entry: Omit<NarrationEntry, "id" | "ts">) => void;
  resetNarration: () => void;
  completeTour: () => void;
  setTourStep: (step: TourStep) => void;
  advanceTour: () => void;
  restartTour: () => void;
  setTourPlacement: (placement: Placement) => void;
  setNominalEvaluation: (evaluation: EvaluateResponse | null) => void;
  setAttackEvaluation: (evaluation: AttackResponse | null) => void;
  resetNominal: () => void;
}

export const nominalPerturbation: Perturbation = {
  n_interferers: 0,
  burst_probability: 0,
  interference_power_dbm: 0,
  kp_index: 0,
  uav_altitude_m: 50,
  uav_drift_m: 0,
  surface_reflectivity: 0.3,
  occlusion_density: 0,
};

const defaultPlacement: Placement = {
  x: 10,
  y: 10,
  height_m: 30,
};

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      placement: defaultPlacement,
      perturbation: nominalPerturbation,
      mode: "explore",
      tourCompleted: false,
      tourStep: 1,
      tourPlacement: defaultPlacement,
      nominalEvaluation: null,
      attackEvaluation: null,
      narrationLog: [],
      setPlacement: (placement) => set({ placement }),
      setPerturbation: (perturbation) => set({ perturbation }),
      setMode: (mode) => set({ mode }),
      addNarration: (entry) =>
        set((state) => ({
          narrationLog: [
            ...state.narrationLog,
            {
              ...entry,
              id: crypto.randomUUID(),
              ts: Date.now(),
            },
          ],
        })),
      resetNarration: () => set({ narrationLog: [] }),
      completeTour: () => set({ tourCompleted: true }),
      setTourStep: (tourStep) => set({ tourStep }),
      advanceTour: () =>
        set((state) => ({
          tourStep: Math.min(4, state.tourStep + 1) as TourStep,
        })),
      restartTour: () =>
        set({
          tourStep: 1,
          tourPlacement: defaultPlacement,
          nominalEvaluation: null,
          attackEvaluation: null,
          narrationLog: [],
        }),
      setTourPlacement: (tourPlacement) => set({ tourPlacement }),
      setNominalEvaluation: (nominalEvaluation) => set({ nominalEvaluation }),
      setAttackEvaluation: (attackEvaluation) => set({ attackEvaluation }),
      resetNominal: () => set({ perturbation: nominalPerturbation, mode: "explore" }),
    }),
    {
      name: "adversial-agentic-wireless-exploration-store",
      partialize: (state) => ({ tourCompleted: state.tourCompleted }),
    },
  ),
);
