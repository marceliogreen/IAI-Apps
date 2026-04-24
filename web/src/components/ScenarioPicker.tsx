import { useScenarios } from "../hooks/useScenarios";
import type { Scenario } from "../types/models";

interface ScenarioPickerProps {
  onSelect: (scenario: Scenario) => void;
}

export function ScenarioPicker({ onSelect }: ScenarioPickerProps) {
  const { data = [], isLoading } = useScenarios();

  return (
    <div className="rounded-xl border border-line bg-white/50 p-3">
      <label className="mb-2 block font-serif text-lg text-ink" htmlFor="scenario-select">
        Load a preset
      </label>
      <select
        id="scenario-select"
        className="w-full rounded-lg border border-line bg-ivory px-3 py-2 font-sans text-sm text-ink"
        defaultValue=""
        disabled={isLoading}
        onChange={(event) => {
          const selected = data.find((item) => item.name === event.target.value);
          if (selected) {
            onSelect(selected);
          }
        }}
      >
        <option value="" disabled>
          {isLoading ? "Loading presets..." : "Choose cached scenario"}
        </option>
        {data.map((scenario) => (
          <option key={scenario.name} value={scenario.name}>
            {scenario.name} · {scenario.category}
          </option>
        ))}
      </select>
    </div>
  );
}
