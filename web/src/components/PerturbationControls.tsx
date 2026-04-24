import type { Perturbation } from "../types/models";

interface SliderSpec {
  key: keyof Perturbation;
  label: string;
  technical: string;
  help: string;
  min: number;
  max: number;
  step: number;
}

const sliderSpecs: SliderSpec[] = [
  {
    key: "n_interferers",
    label: "Jamming sources nearby",
    technical: "n_interferers",
    help: "How many nearby jamming emitters interfere with the link budget.",
    min: 0,
    max: 5,
    step: 1,
  },
  {
    key: "burst_probability",
    label: "How often they burst",
    technical: "burst_probability",
    help: "Probability of bursty interference events over time.",
    min: 0,
    max: 0.8,
    step: 0.01,
  },
  {
    key: "interference_power_dbm",
    label: "How loud the jamming is",
    technical: "interference_power_dbm",
    help: "Peak jamming power level in dBm.",
    min: 0,
    max: 20,
    step: 0.1,
  },
  {
    key: "kp_index",
    label: "Geomagnetic storm strength",
    technical: "kp_index",
    help: "Space weather disturbance index (Kp 0 to 9).",
    min: 0,
    max: 9,
    step: 0.1,
  },
  {
    key: "uav_altitude_m",
    label: "UAV relay altitude",
    technical: "uav_altitude_m",
    help: "Altitude of UAV relay in meters.",
    min: 20,
    max: 200,
    step: 1,
  },
  {
    key: "uav_drift_m",
    label: "UAV position drift",
    technical: "uav_drift_m",
    help: "Horizontal drift radius for UAV relay movement.",
    min: 0,
    max: 30,
    step: 0.5,
  },
  {
    key: "surface_reflectivity",
    label: "How reflective the buildings are",
    technical: "surface_reflectivity",
    help: "Higher values increase multipath reflection effects.",
    min: 0.1,
    max: 0.95,
    step: 0.01,
  },
  {
    key: "occlusion_density",
    label: "How cluttered the urban area is",
    technical: "occlusion_density",
    help: "Obstacle and blockage density affecting line-of-sight.",
    min: 0,
    max: 0.9,
    step: 0.01,
  },
];

interface PerturbationControlsProps {
  value: Perturbation;
  onChange: (next: Perturbation) => void;
}

export function PerturbationControls({ value, onChange }: PerturbationControlsProps) {
  return (
    <div className="space-y-4">
      {sliderSpecs.map((spec) => {
        const current = value[spec.key];
        return (
          <label key={spec.key} className="block rounded-xl border border-line bg-white/40 p-3">
            <div className="mb-1 flex items-start justify-between gap-2">
              <div>
                <p className="font-sans text-sm font-semibold text-ink">{spec.label}</p>
                <p className="font-mono text-xs text-stone">{spec.technical}</p>
              </div>
              <span
                className="inline-flex h-5 w-5 items-center justify-center rounded-full border border-line text-xs text-stone"
                title={spec.help}
              >
                ?
              </span>
            </div>
            <div className="flex items-center gap-3">
              <input
                type="range"
                min={spec.min}
                max={spec.max}
                step={spec.step}
                value={current}
                onChange={(event) => {
                  const numericValue = Number(event.target.value);
                  onChange({ ...value, [spec.key]: numericValue });
                }}
                className="h-2 w-full cursor-pointer appearance-none rounded-lg bg-tealSoft"
              />
              <span className="w-14 text-right font-mono text-xs text-slate">{current.toFixed(2)}</span>
            </div>
          </label>
        );
      })}
    </div>
  );
}
