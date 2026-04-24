import type { EvaluateResponse } from "../types/models";
import { Heatmap } from "./Heatmap";

interface ComparisonViewProps {
  before: EvaluateResponse;
  after: EvaluateResponse;
  third?: EvaluateResponse;
  thirdTitle?: string;
}

function minMax(grid: number[][]): { min: number; max: number } {
  let min = Number.POSITIVE_INFINITY;
  let max = Number.NEGATIVE_INFINITY;
  for (const row of grid) {
    for (const value of row) {
      min = Math.min(min, value);
      max = Math.max(max, value);
    }
  }
  return { min, max };
}

export function ComparisonView({ before, after, third, thirdTitle = "AI Recommended" }: ComparisonViewProps) {
  const all = [before.snr_grid, after.snr_grid, ...(third ? [third.snr_grid] : [])];
  const bounds = all.map(minMax);
  const zMin = Math.min(...bounds.map((b) => b.min));
  const zMax = Math.max(...bounds.map((b) => b.max));

  const coverageBefore = (1 - before.p_out) * 100;
  const coverageAfter = (1 - after.p_out) * 100;
  const coverageLost = coverageAfter - coverageBefore;
  const snrDrop = after.snr_5 - before.snr_5;

  return (
    <section className="space-y-3">
      <div className={`grid gap-3 ${third ? "grid-cols-1 xl:grid-cols-3" : "grid-cols-1 lg:grid-cols-2"}`}>
        <div className="rounded-xl border border-line bg-white/40 p-2">
          <p className="mb-2 font-serif text-lg text-ink">Before</p>
          <Heatmap
            snrGrid={before.snr_grid}
            placement={{ x: 10, y: 10, height_m: 30 }}
            zMin={zMin}
            zMax={zMax}
            showPlacement={false}
          />
        </div>

        <div className="rounded-xl border border-line bg-white/40 p-2">
          <p className="mb-2 font-serif text-lg text-ink">After</p>
          <Heatmap
            snrGrid={after.snr_grid}
            placement={{ x: 10, y: 10, height_m: 30 }}
            zMin={zMin}
            zMax={zMax}
            showPlacement={false}
          />
        </div>

        {third ? (
          <div className="rounded-xl border border-line bg-white/40 p-2">
            <p className="mb-2 font-serif text-lg text-ink">{thirdTitle}</p>
            <Heatmap
              snrGrid={third.snr_grid}
              placement={{ x: 10, y: 10, height_m: 30 }}
              zMin={zMin}
              zMax={zMax}
              showPlacement={false}
            />
          </div>
        ) : null}
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        <article className="rounded-xl border border-line bg-goldSoft p-3">
          <p className="font-mono text-xs uppercase tracking-wider text-stone">Coverage delta</p>
          <p className="font-serif text-3xl text-ink">{coverageLost.toFixed(1)}%</p>
        </article>

        <article className="rounded-xl border border-line bg-tealSoft p-3">
          <p className="font-mono text-xs uppercase tracking-wider text-stone">SNR floor delta</p>
          <p className="font-serif text-3xl text-ink">{snrDrop.toFixed(2)} dB</p>
        </article>
      </div>
    </section>
  );
}
