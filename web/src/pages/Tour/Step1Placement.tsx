import { motion } from "framer-motion";
import { useMemo, useState } from "react";
import { Heatmap } from "../../components/Heatmap";
import type { Placement } from "../../types/models";
import { tourCopy } from "./tourCopy";

interface Step1PlacementProps {
  placement: Placement;
  onPlacementSelect: (placement: Placement) => void;
  onReadyChange: (ready: boolean) => void;
}

const flatGrid = Array.from({ length: 20 }, () => Array.from({ length: 20 }, () => 0));

export function Step1Placement({ placement, onPlacementSelect, onReadyChange }: Step1PlacementProps) {
  const [selected, setSelected] = useState(false);

  const ringStyle = useMemo(
    () => ({
      left: `${((placement.x + 0.5) / 20) * 100}%`,
      top: `${((placement.y + 0.5) / 20) * 100}%`,
    }),
    [placement.x, placement.y],
  );

  return (
    <motion.section
      key="step1"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="grid grid-cols-1 gap-6 lg:grid-cols-2"
    >
      <div className="space-y-4">
        <h2 className="font-serif text-5xl font-bold text-ink">{tourCopy.steps[1].title}</h2>
        <p className="text-lg text-stone">{tourCopy.steps[1].subtitle}</p>
      </div>

      <div className="relative rounded-xl border border-line bg-white/40 p-3">
        <Heatmap
          snrGrid={flatGrid}
          placement={placement}
          showPlacement={false}
          showGridlines
          showColorbar={false}
          onCellClick={(x, y) => {
            const next = { ...placement, x, y };
            onPlacementSelect(next);
            setSelected(true);
            onReadyChange(true);
          }}
        />

        {selected ? (
          <motion.div
            className="pointer-events-none absolute h-5 w-5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-gold"
            style={ringStyle}
            initial={{ scale: 0, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.3, ease: "easeOut" }}
          />
        ) : null}

        <div className="mt-3 flex justify-end">
          <button
            type="button"
            onClick={() => {
              onPlacementSelect(placement);
              setSelected(true);
              onReadyChange(true);
            }}
            className="rounded-lg border border-line px-3 py-2 text-sm text-slate hover:bg-ivory"
          >
            Use current placement
          </button>
        </div>
      </div>
    </motion.section>
  );
}
