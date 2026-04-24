import { motion } from "framer-motion";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ComparisonView } from "../../components/ComparisonView";
import { useOptimize } from "../../hooks/useOptimize";
import { useAppStore } from "../../state/store";
import type { AttackResponse, EvaluateResponse } from "../../types/models";
import { toNarrationEntry, tourCopy } from "./tourCopy";

interface Step4RevealProps {
  nominal: EvaluateResponse;
  attack: AttackResponse;
}

export function Step4Reveal({ nominal, attack }: Step4RevealProps) {
  const navigate = useNavigate();
  const completeTour = useAppStore((state) => state.completeTour);
  const addNarration = useAppStore((state) => state.addNarration);

  const [third, setThird] = useState<EvaluateResponse | undefined>(undefined);
  const optimizeMutation = useOptimize();

  const coverageBefore = (1 - nominal.p_out) * 100;
  const coverageAfter = (1 - attack.p_out) * 100;
  const coverageLostPct = Math.max(0, coverageBefore - coverageAfter);
  const snrFloorDrop = nominal.snr_5 - attack.snr_5;

  const coverageTone = useMemo(() => {
    if (coverageLostPct > 20) {
      return "text-red-600";
    }
    if (coverageLostPct > 10) {
      return "text-gold";
    }
    return "text-teal";
  }, [coverageLostPct]);

  return (
    <motion.section
      key="step4"
      initial={{ opacity: 0, x: 50 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.45 }}
      className="space-y-4"
    >
      <div>
        <h2 className="font-serif text-4xl text-ink">{tourCopy.steps[4].title}</h2>
        <p className="mt-2 text-stone">{tourCopy.steps[4].subtitle}</p>
      </div>

      <ComparisonView before={nominal} after={attack} third={third} />

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        <article className="rounded-xl border border-line bg-white/40 p-3">
          <p className="font-mono text-xs uppercase tracking-wider text-stone">Coverage lost</p>
          <p className={`font-serif text-3xl ${coverageTone}`}>-{coverageLostPct.toFixed(1)}%</p>
        </article>

        <article className="rounded-xl border border-line bg-white/40 p-3">
          <p className="font-mono text-xs uppercase tracking-wider text-stone">SNR floor dropped</p>
          <p className="font-serif text-3xl text-ink">-{snrFloorDrop.toFixed(2)} dB</p>
        </article>
      </div>

      <p className="text-stone">{tourCopy.dynamic.revealMessage(coverageLostPct)}</p>

      <div className="flex flex-wrap gap-3">
        <motion.button
          type="button"
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={() => {
            optimizeMutation.mutate(
              { n_init: 5, n_iterations: 10 },
              {
                onSuccess: (result) => {
                  setThird(result.robust_evaluation);
                  addNarration(toNarrationEntry("optimizer", "Optimizer found a more robust placement candidate."));
                },
              },
            );
          }}
          disabled={optimizeMutation.isPending}
          className="rounded-xl bg-teal px-5 py-3 font-semibold text-ivory disabled:opacity-70"
        >
          {optimizeMutation.isPending ? "Computing recommendation..." : tourCopy.steps[4].recommendation}
        </motion.button>

        <motion.button
          type="button"
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={() => {
            completeTour();
            navigate("/freeplay");
          }}
          className="rounded-xl border border-teal px-5 py-3 font-semibold text-teal"
        >
          {tourCopy.steps[4].continue}
        </motion.button>
      </div>
    </motion.section>
  );
}
