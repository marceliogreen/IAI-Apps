import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useAttack } from "../hooks/useAttack";
import { useEvaluate } from "../hooks/useEvaluate";
import { AttackButton } from "../components/AttackButton";
import { MetricCard } from "../components/MetricCard";
import { PerturbationControls } from "../components/PerturbationControls";
import { PlacementPicker } from "../components/PlacementPicker";
import { ScenarioPicker } from "../components/ScenarioPicker";
import { NarrationTicker } from "../components/NarrationTicker";
import { ComparisonView } from "../components/ComparisonView";
import { nominalPerturbation, useAppStore } from "../state/store";
import type { Perturbation } from "../types/models";

const fallbackGrid = Array.from({ length: 20 }, (_, y) =>
  Array.from({ length: 20 }, (_, x) => 20 - Math.hypot(x - 10, y - 10)),
);

export function FreePlay() {
  const placement = useAppStore((state) => state.placement);
  const perturbation = useAppStore((state) => state.perturbation);
  const tourCompleted = useAppStore((state) => state.tourCompleted);
  const setPlacement = useAppStore((state) => state.setPlacement);
  const setPerturbation = useAppStore((state) => state.setPerturbation);
  const resetNominal = useAppStore((state) => state.resetNominal);
  const setMode = useAppStore((state) => state.setMode);
  const narrationLog = useAppStore((state) => state.narrationLog);
  const addNarration = useAppStore((state) => state.addNarration);

  const [draftPerturbation, setDraftPerturbation] = useState<Perturbation>(perturbation);
  const [attackVisualLoading, setAttackVisualLoading] = useState(false);

  useEffect(() => {
    setDraftPerturbation(perturbation);
  }, [perturbation]);

  useEffect(() => {
    const handle = window.setTimeout(() => {
      setPerturbation(draftPerturbation);
    }, 300);
    return () => window.clearTimeout(handle);
  }, [draftPerturbation, setPerturbation]);

  const evaluateQuery = useEvaluate({ placement, perturbation });
  const attackMutation = useAttack();

  const metrics = useMemo(() => {
    const data = evaluateQuery.data;
    return {
      pOut: data?.p_out ?? 0,
      snr5: data?.snr_5 ?? 0,
      worstCase: data?.worst_case_loss ?? 0,
    };
  }, [evaluateQuery.data]);

  const baselineForComparison = evaluateQuery.data;
  const attackForComparison = attackMutation.data;

  return (
    <main className="min-h-screen bg-ivory px-4 py-5 md:px-8">
      <header className="mx-auto mb-4 flex w-full max-w-[1400px] items-end justify-between border-b border-line pb-4">
        <div>
          <h1 className="font-serif text-4xl text-ink">AdvWireless Studio</h1>
          <p className="font-sans text-sm text-stone">Free Play Mode</p>
        </div>
        {tourCompleted ? (
          <Link className="font-mono text-xs text-stone underline" to="/tour">
            ← Return to tour
          </Link>
        ) : null}
      </header>

      <div className="mx-auto grid w-full max-w-[1400px] grid-cols-1 gap-5 lg:grid-cols-5">
        <section className="space-y-4 lg:col-span-3">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <MetricCard label="P_out" value={metrics.pOut.toFixed(3)} tone="gold" />
            <MetricCard label="SNR_5" value={metrics.snr5.toFixed(2)} hint="dB" tone="teal" />
            <MetricCard label="Worst-case loss" value={metrics.worstCase.toFixed(3)} tone="gold" />
          </div>

          <PlacementPicker
            snrGrid={evaluateQuery.data?.snr_grid ?? fallbackGrid}
            placement={placement}
            onPlacementChange={setPlacement}
          />
        </section>

        <aside className="space-y-4 lg:col-span-2">
          <ScenarioPicker
            onSelect={(scenario) => {
              setPlacement(scenario.placement);
              setPerturbation(scenario.perturbation);
              setMode("explore");
            }}
          />

          <section className="rounded-xl border border-line bg-white/40 p-4">
            <h2 className="font-serif text-2xl text-ink">Adversary controls</h2>
            <p className="mb-3 mt-1 text-sm text-stone">Tune the perturbation vector and watch resilience shift live.</p>
            <PerturbationControls value={draftPerturbation} onChange={setDraftPerturbation} />

            <div className="mt-3 flex gap-3">
              <button
                type="button"
                onClick={() => {
                  setDraftPerturbation(nominalPerturbation);
                  resetNominal();
                }}
                className="flex-1 rounded-xl border border-line px-4 py-2 font-sans text-sm text-slate hover:bg-tealSoft"
              >
                Reset to nominal
              </button>
            </div>

            <AttackButton
              loading={attackVisualLoading || attackMutation.isPending}
              onClick={() => {
                setMode("attack");
                addNarration({ source: "agent", level: "info", message: "Launching adversarial attack in Free Play mode..." });
                const startedAt = Date.now();
                setAttackVisualLoading(true);
                attackMutation.mutate(
                  {
                    placement,
                    generations: 20,
                    population: 6,
                  },
                  {
                    onSuccess: (result) => {
                      setPerturbation(result.found_perturbation);
                      setDraftPerturbation(result.found_perturbation);
                      addNarration({
                        source: "sim",
                        level: "success",
                        message: `Attack complete. Worst-case loss: ${result.worst_case_loss.toFixed(2)}`,
                      });

                      const elapsed = Date.now() - startedAt;
                      const remaining = Math.max(0, 400 - elapsed);
                      window.setTimeout(() => setAttackVisualLoading(false), remaining);
                    },
                    onError: () => {
                      addNarration({
                        source: "sim",
                        level: "warning",
                        message: "Attack failed. Check backend availability.",
                      });
                      const elapsed = Date.now() - startedAt;
                      const remaining = Math.max(0, 400 - elapsed);
                      window.setTimeout(() => setAttackVisualLoading(false), remaining);
                    },
                  },
                );
              }}
            />
          </section>

          <NarrationTicker entries={narrationLog} />
          {baselineForComparison && attackForComparison ? (
            <ComparisonView before={baselineForComparison} after={attackForComparison} />
          ) : null}
        </aside>
      </div>
    </main>
  );
}
