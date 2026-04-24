import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useMemo, useState } from "react";
import { Heatmap } from "../../components/Heatmap";
import { NarrationTicker } from "../../components/NarrationTicker";
import { useAttackStream } from "../../hooks/useAttackStream";
import { useAppStore } from "../../state/store";
import type { AttackResponse, EvaluateResponse, Placement } from "../../types/models";
import { toNarrationEntry, tourCopy } from "./tourCopy";

interface Step3AttackProps {
  placement: Placement;
  nominal: EvaluateResponse;
  backendAvailable: boolean;
  onComplete: (attack: AttackResponse) => void;
  onReadyChange: (ready: boolean) => void;
}

function degradeGrid(base: number[][], loss: number, generation: number): number[][] {
  const scale = Math.min(1, generation / 20);
  const drop = Math.max(0, loss) * (0.45 + scale * 0.35);
  return base.map((row, yi) =>
    row.map((value, xi) => {
      const band = Math.sin((xi + yi) / 4) * 0.25;
      return value - drop + band;
    }),
  );
}

export function Step3Attack({ placement, nominal, backendAvailable, onComplete, onReadyChange }: Step3AttackProps) {
  const [launched, setLaunched] = useState(false);
  const [liveGrid, setLiveGrid] = useState<number[][]>(nominal.snr_grid);
  const [localEntries, setLocalEntries] = useState<number>(0);

  const addNarration = useAppStore((state) => state.addNarration);
  const entries = useAppStore((state) => state.narrationLog);
  const resetNarration = useAppStore((state) => state.resetNarration);

  const stream = useAttackStream();

  useEffect(() => {
    onReadyChange(false);
    resetNarration();
    setLiveGrid(nominal.snr_grid);
  }, [nominal.snr_grid, onReadyChange, resetNarration]);

  const launchAttack = () => {
    if (stream.isRunning || launched) {
      return;
    }
    setLaunched(true);
    addNarration(toNarrationEntry("agent", "Launching adversarial search..."));

    if (!backendAvailable) {
      window.setTimeout(() => {
        const synthetic: AttackResponse = {
          found_perturbation: {
            n_interferers: 3,
            burst_probability: 0.8,
            interference_power_dbm: -85,
            kp_index: 2,
            uav_altitude_m: 60,
            uav_drift_m: 14,
            surface_reflectivity: 0.75,
            occlusion_density: 0.55,
          },
          p_out: Math.min(0.98, nominal.p_out + 0.18),
          snr_5: nominal.snr_5 - 4.6,
          tau_99: nominal.tau_99 + 4,
          worst_case_loss: 6.2,
          snr_grid: degradeGrid(nominal.snr_grid, 6.2, 20),
          generations_run: 20,
          loss_history: Array.from({ length: 20 }, (_, i) => 2 + i * 0.21),
        };

        addNarration(toNarrationEntry("sim", "Backend unavailable. Replaying cached adversarial attack."));
        setLiveGrid(synthetic.snr_grid);
        onComplete(synthetic);
        onReadyChange(true);
      }, 850);
      return;
    }

    stream.start(
      { placement, generations: 20, population: 6 },
      {
        onGeneration: (message) => {
          setLocalEntries((count) => count + 1);
          addNarration(toNarrationEntry("sim", tourCopy.stream.generationText(message.gen, message.best_loss)));
          setLiveGrid(degradeGrid(nominal.snr_grid, message.best_loss, message.gen));
        },
        onComplete: (result) => {
          addNarration(toNarrationEntry("agent", "Attack search complete. Worst-case conditions locked in."));
          setLiveGrid(result.snr_grid);
          onComplete(result);
          onReadyChange(true);
        },
        onError: (error) => {
          addNarration(toNarrationEntry("sim", `Attack stream failed: ${error}`));
          onReadyChange(true);
        },
      },
    );
  };

  const showLaunch = useMemo(() => !launched && !stream.isRunning, [launched, stream.isRunning]);

  return (
    <motion.section
      key="step3"
      initial={{ opacity: 0, x: 50 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.45 }}
      className="space-y-4"
    >
      <div>
        <h2 className="font-serif text-4xl text-ink">{tourCopy.steps[3].title}</h2>
        <p className="mt-2 text-stone">{tourCopy.steps[3].subtitle}</p>
      </div>

      <div className="relative rounded-xl border border-line bg-white/40 p-3">
        <Heatmap snrGrid={liveGrid} placement={placement} />

        <AnimatePresence>
          {showLaunch ? (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 flex items-center justify-center"
            >
              <motion.button
                type="button"
                onClick={launchAttack}
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                animate={{ scale: [1, 1.05, 1] }}
                transition={{ duration: 2, repeat: Infinity }}
                className="h-16 w-[220px] rounded-xl border-2 border-gold bg-teal text-lg font-semibold text-ivory"
              >
                {tourCopy.steps[3].launch}
              </motion.button>
            </motion.div>
          ) : null}
        </AnimatePresence>

        {stream.isRunning ? (
          <div className="absolute inset-x-0 bottom-4 flex justify-center">
            <div className="inline-flex items-center gap-2 rounded-full bg-ivory/90 px-4 py-2 text-sm text-slate">
              <span className="h-4 w-4 animate-spin rounded-full border-2 border-teal border-t-transparent" />
              {tourCopy.steps[3].launchRunning}
            </div>
          </div>
        ) : null}
      </div>

      <motion.div initial={{ opacity: 0 }} animate={{ opacity: localEntries > 0 || stream.isRunning ? 1 : 0 }}>
        <NarrationTicker entries={entries} maxVisible={5} />
      </motion.div>
    </motion.section>
  );
}
