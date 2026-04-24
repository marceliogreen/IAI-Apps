import { Heatmap } from "./Heatmap";
import type { Placement } from "../types/models";

interface PlacementPickerProps {
  snrGrid: number[][];
  placement: Placement;
  onPlacementChange: (placement: Placement) => void;
}

export function PlacementPicker({ snrGrid, placement, onPlacementChange }: PlacementPickerProps) {
  return (
    <section className="rounded-2xl border border-line bg-ivory p-3">
      <div className="mb-2 flex items-center justify-between">
        <h3 className="font-serif text-xl text-ink">Placement map</h3>
        <p className="font-mono text-xs text-stone">Click a cell to reposition</p>
      </div>
      <Heatmap
        snrGrid={snrGrid}
        placement={placement}
        onCellClick={(x, y) => onPlacementChange({ ...placement, x, y })}
      />
    </section>
  );
}
