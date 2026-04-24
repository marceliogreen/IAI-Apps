import { AnimatePresence, motion } from "framer-motion";
import type { NarrationEntry } from "../types/models";

interface NarrationTickerProps {
  entries: NarrationEntry[];
  maxVisible?: number;
}

const sourceClass: Record<NarrationEntry["source"], string> = {
  agent: "text-teal",
  sim: "text-stone",
  optimizer: "text-gold",
};

export function NarrationTicker({ entries, maxVisible = 5 }: NarrationTickerProps) {
  const visible = entries.slice(-maxVisible);

  return (
    <div className="rounded-xl border border-line bg-white/30 p-3">
      <p className="mb-2 font-mono text-xs uppercase tracking-wider text-stone">Narration</p>
      <div className="max-h-40 space-y-2 overflow-y-auto pr-1">
        <AnimatePresence initial={false}>
          {visible.map((entry) => (
            <motion.div
              key={entry.id}
              initial={{ y: 20, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              exit={{ y: -10, opacity: 0 }}
              transition={{ duration: 0.25 }}
              className={`font-mono text-xs ${sourceClass[entry.source]}`}
            >
              {entry.message}
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </div>
  );
}
