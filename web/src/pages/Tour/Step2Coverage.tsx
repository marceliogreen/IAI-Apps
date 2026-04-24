import { motion } from "framer-motion";
import { useEffect, useMemo } from "react";
import { Heatmap } from "../../components/Heatmap";
import { MetricCard } from "../../components/MetricCard";
import { useEvaluate } from "../../hooks/useEvaluate";
import { nominalPerturbation } from "../../state/store";
import type { EvaluateResponse, Placement } from "../../types/models";
import { tourCopy } from "./tourCopy";

interface Step2CoverageProps {
  placement: Placement;
  backendAvailable: boolean;
  fallbackEvaluation: EvaluateResponse;
  onEvaluation: (evaluation: EvaluateResponse) => void;
  onReadyChange: (ready: boolean) => void;
}

export function Step2Coverage({
  placement,
  backendAvailable,
  fallbackEvaluation,
  onEvaluation,
  onReadyChange,
}: Step2CoverageProps) {
  const query = useEvaluate({ placement, perturbation: nominalPerturbation });
  const evaluation = backendAvailable && query.data ? query.data : fallbackEvaluation;

  useEffect(() => {
    onEvaluation(evaluation);
    onReadyChange(Boolean(evaluation));
  }, [evaluation, onEvaluation, onReadyChange]);

  const coveragePct = useMemo(() => (1 - evaluation.p_out) * 100, [evaluation.p_out]);

  return (
    <motion.section
      key="step2"
      initial={{ opacity: 0, x: 50 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.45 }}
      className="space-y-5"
    >
      <div className="space-y-2">
        <h2 className="font-serif text-4xl text-ink">{tourCopy.steps[2].title}</h2>
        <p className="text-lg text-stone">{tourCopy.steps[2].subtitle}</p>
      </div>

      <motion.div initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.6 }}>
        <Heatmap snrGrid={evaluation.snr_grid} placement={placement} />
      </motion.div>

      <motion.div
        initial="hidden"
        animate="show"
        variants={{
          hidden: {},
          show: {
            transition: {
              staggerChildren: 0.12,
            },
          },
        }}
        className="grid grid-cols-1 gap-3 md:grid-cols-2"
      >
        <motion.div variants={{ hidden: { opacity: 0, y: 12 }, show: { opacity: 1, y: 0 } }}>
          <MetricCard label="Coverage" value={`${coveragePct.toFixed(1)}%`} hint="strong signal area" tone="teal" />
        </motion.div>
        <motion.div variants={{ hidden: { opacity: 0, y: 12 }, show: { opacity: 1, y: 0 } }}>
          <MetricCard label="Worst 5% SNR" value={`${evaluation.snr_5.toFixed(2)} dB`} tone="gold" />
        </motion.div>
      </motion.div>

      <p className="text-stone">
        Your antenna covers {coveragePct.toFixed(1)}% of the area. {tourCopy.dynamic.nominalMessage(evaluation.p_out)}
      </p>
    </motion.section>
  );
}
