import type { NarrationEntry } from "../../types/models";

export const tourCopy = {
  bannerOffline: "Backend not running. Live demo unavailable, showing cached scenarios only.",
  landing: {
    start: "Start the demo →",
    freePlay: "Free play mode",
    freePlayLocked: "Complete the tour to unlock",
    retake: "Retake tour",
  },
  steps: {
    1: {
      title: "First, place your antenna.",
      subtitle: "Click anywhere on the map. Try a city corner, or right in the middle.",
      next: "Next →",
    },
    2: {
      title: "Here's how your placement performs on a normal day.",
      subtitle: "Your baseline coverage is now visible.",
      next: "Next →",
    },
    3: {
      title: "Now let's see what happens if conditions go wrong.",
      subtitle:
        "An AI adversary will search for the worst possible conditions for your placement. This takes about 10 seconds.",
      launch: "Launch Attack",
      launchRunning: "Launching attack...",
      next: "Reveal impact →",
    },
    4: {
      title: "Here's what the adversary found.",
      subtitle: "Compare before and after under worst-case stress.",
      recommendation: "Show me the AI's recommendation",
      continue: "Continue to Free Play",
    },
  },
  dynamic: {
    nominalMessage: (pOut: number) => {
      if (pOut < 0.1) {
        return "Looks good so far.";
      }
      if (pOut <= 0.3) {
        return "Not bad, but there's room to improve.";
      }
      return "This placement is already struggling.";
    },
    revealMessage: (coverageLostPct: number) =>
      `Your placement lost ${coverageLostPct.toFixed(1)}% of its coverage under the worst case the AI could find. Want to see if there's a better spot?`,
  },
  stream: {
    generationText: (generation: number, bestLoss: number): string => {
      const templates = [
        "testing interference burst patterns",
        "probing UAV drift and relay instability",
        "exploring geomagnetic stress profiles",
        "searching denser urban clutter combinations",
      ];
      const template = templates[generation % templates.length];
      return `Generation ${generation}: ${template} (best loss ${bestLoss.toFixed(2)})`;
    },
  },
} as const;

export function toNarrationEntry(source: NarrationEntry["source"], message: string): Omit<NarrationEntry, "id" | "ts"> {
  return {
    source,
    level: source === "optimizer" ? "success" : "info",
    message,
  };
}
