import { motion } from "framer-motion";
import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useAppStore } from "../state/store";

interface LandingProps {
  backendAvailable: boolean;
}

export function Landing({ backendAvailable }: LandingProps) {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const tourCompleted = useAppStore((state) => state.tourCompleted);
  const [shakeFreePlay, setShakeFreePlay] = useState(false);

  const skipLock = searchParams.get("skip") === "true";
  const freePlayUnlocked = tourCompleted || skipLock;

  const attemptFreePlay = () => {
    if (freePlayUnlocked) {
      navigate("/freeplay");
      return;
    }

    setShakeFreePlay(true);
    window.setTimeout(() => setShakeFreePlay(false), 450);
  };

  return (
    <main className="min-h-screen bg-ivory px-6 py-16 text-ink">
      <div className="mx-auto flex max-w-4xl flex-col items-center text-center">
        {!backendAvailable ? (
          <div className="mb-6 rounded-xl border border-gold bg-goldSoft px-4 py-3 text-sm text-slate">
            Backend is unavailable. The guided tour will run with cached fallback data.
          </div>
        ) : null}

        {tourCompleted ? (
          <button
            type="button"
            onClick={() => navigate("/freeplay")}
            className="mb-8 font-mono text-xs text-stone underline decoration-line"
          >
            Skip to Free Play
          </button>
        ) : null}

        <p className="font-mono text-xs uppercase tracking-[0.18em] text-stone">CPSC 7760 · Term Project</p>

        <h1 className="mt-6 max-w-3xl font-serif text-5xl font-bold leading-tight text-ink md:text-6xl">
          What if someone tried to break your network?
        </h1>

        <p className="mt-6 max-w-2xl font-sans text-lg text-stone">
          An interactive tour of adversarial AI for wireless network placement.
        </p>

        <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
          <button
            type="button"
            onClick={() => navigate("/tour")}
            className="rounded-xl bg-teal px-7 py-4 font-sans text-lg font-semibold text-ivory shadow-sm transition hover:opacity-95"
          >
            Start the demo →
          </button>
          <motion.button
            type="button"
            onClick={attemptFreePlay}
            animate={shakeFreePlay ? { x: [0, -8, 8, -6, 6, 0] } : { x: 0 }}
            transition={{ duration: 0.4 }}
            className={`rounded-xl border border-teal px-7 py-4 font-sans text-lg font-semibold text-teal transition hover:bg-tealSoft ${
              freePlayUnlocked ? "opacity-100" : "opacity-60"
            }`}
            title={freePlayUnlocked ? "" : "Complete the guided demo first to unlock Free Play."}
          >
            Free play mode
          </motion.button>
        </div>

        {!freePlayUnlocked ? (
          <p className="mt-3 text-sm text-stone">Complete the guided demo to unlock Free Play.</p>
        ) : null}

        {tourCompleted ? (
          <button
            type="button"
            onClick={() => navigate("/tour")}
            className="mt-3 text-sm text-stone underline"
          >
            Retake guided tour
          </button>
        ) : null}
      </div>
    </main>
  );
}
