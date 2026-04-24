import { AnimatePresence, motion } from "framer-motion";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { StepDots } from "../../components/StepDots";
import { useAppStore } from "../../state/store";
import type { AttackResponse, EvaluateResponse } from "../../types/models";
import { Step1Placement } from "./Step1Placement";
import { Step2Coverage } from "./Step2Coverage";
import { Step3Attack } from "./Step3Attack";
import { Step4Reveal } from "./Step4Reveal";
import { tourCopy } from "./tourCopy";

interface TourShellProps {
  backendAvailable: boolean;
}

const fallbackEvaluation: EvaluateResponse = {
  snr_grid: Array.from({ length: 20 }, (_, y) =>
    Array.from({ length: 20 }, (_, x) => 20 - Math.hypot(x - 10, y - 10) - (x > 10 ? (x - 10) * 1.1 : 0)),
  ),
  p_out: 0.22,
  snr_5: -11.47,
  tau_99: 24,
  worst_case_loss: 4.92,
};

export function TourShell({ backendAvailable }: TourShellProps) {
  const navigate = useNavigate();
  const tourStep = useAppStore((state) => state.tourStep);
  const tourPlacement = useAppStore((state) => state.tourPlacement);
  const advanceTour = useAppStore((state) => state.advanceTour);
  const restartTour = useAppStore((state) => state.restartTour);
  const setTourPlacement = useAppStore((state) => state.setTourPlacement);
  const nominalEvaluation = useAppStore((state) => state.nominalEvaluation);
  const attackEvaluation = useAppStore((state) => state.attackEvaluation);
  const setNominalEvaluation = useAppStore((state) => state.setNominalEvaluation);
  const setAttackEvaluation = useAppStore((state) => state.setAttackEvaluation);

  const [ready, setReady] = useState(false);

  const currentNominal = nominalEvaluation ?? fallbackEvaluation;

  const currentStep = useMemo(() => {
    if (tourStep === 1) {
      return (
        <Step1Placement
          placement={tourPlacement}
          onPlacementSelect={(placement) => {
            setTourPlacement(placement);
          }}
          onReadyChange={setReady}
        />
      );
    }

    if (tourStep === 2) {
      return (
        <Step2Coverage
          placement={tourPlacement}
          backendAvailable={backendAvailable}
          fallbackEvaluation={fallbackEvaluation}
          onEvaluation={setNominalEvaluation}
          onReadyChange={setReady}
        />
      );
    }

    if (tourStep === 3) {
      return (
        <Step3Attack
          placement={tourPlacement}
          nominal={currentNominal}
          backendAvailable={backendAvailable}
          onComplete={(result: AttackResponse) => setAttackEvaluation(result)}
          onReadyChange={setReady}
        />
      );
    }

    if (!attackEvaluation) {
      return (
        <div className="rounded-xl border border-line bg-white/40 p-6 text-stone">
          Attack result missing. Restart the tour to continue.
        </div>
      );
    }

    return <Step4Reveal nominal={currentNominal} attack={attackEvaluation} />;
  }, [
    attackEvaluation,
    backendAvailable,
    currentNominal,
    setAttackEvaluation,
    setNominalEvaluation,
    setTourPlacement,
    tourPlacement,
    tourStep,
  ]);

  const nextDisabled = tourStep < 4 && !ready;

  return (
    <main className="min-h-screen bg-ivory px-6 py-8 text-ink">
      <div className="mx-auto max-w-[1400px] space-y-6">
        <header className="flex items-center justify-between border-b border-line pb-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wider text-stone">Step {tourStep} of 4</p>
            <StepDots total={4} current={tourStep} />
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => {
                restartTour();
                setReady(false);
              }}
              className="rounded-lg border border-line px-3 py-2 text-sm text-slate"
            >
              Restart
            </button>
            <button type="button" onClick={() => navigate("/")} className="text-sm text-stone underline">
              Exit tour
            </button>
          </div>
        </header>

        <AnimatePresence mode="wait">
          <motion.div key={tourStep} initial={{ opacity: 0, x: 50 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -25 }}>
            {currentStep}
          </motion.div>
        </AnimatePresence>

        {tourStep < 4 ? (
          <div className="flex justify-between pt-3">
            <button
              type="button"
              onClick={() => {
                if (tourStep > 1) {
                  useAppStore.getState().setTourStep((tourStep - 1) as 1 | 2 | 3 | 4);
                  setReady(true);
                }
              }}
              disabled={tourStep === 1}
              className="rounded-xl border border-line px-5 py-3 text-slate disabled:opacity-40"
            >
              ← Back
            </button>

            <button
              type="button"
              disabled={nextDisabled}
              onClick={() => {
                advanceTour();
                setReady(false);
              }}
              className="rounded-xl bg-teal px-5 py-3 font-semibold text-ivory disabled:opacity-50"
            >
              {tourStep === 3 ? tourCopy.steps[3].next : "Next →"}
            </button>
          </div>
        ) : null}
      </div>
    </main>
  );
}
