import type { ReactNode } from "react";

interface MetricCardProps {
  label: string;
  value: string;
  hint?: ReactNode;
  tone?: "teal" | "gold";
}

export function MetricCard({ label, value, hint, tone = "teal" }: MetricCardProps) {
  const bgClass = tone === "gold" ? "bg-goldSoft" : "bg-tealSoft";

  return (
    <article className={`rounded-xl border border-line p-4 ${bgClass}`}>
      <p className="font-mono text-xs uppercase tracking-wider text-stone">{label}</p>
      <p className="mt-1 font-serif text-3xl text-ink">{value}</p>
      {hint ? <p className="mt-1 text-sm text-slate">{hint}</p> : null}
    </article>
  );
}
