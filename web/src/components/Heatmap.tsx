import type { ComponentType } from "react";
import factoryModule from "react-plotly.js/factory";
import type { PlotParams } from "react-plotly.js";
import type * as Plotly from "plotly.js";
import PlotlyModule from "plotly.js-dist-min";
import type { Placement } from "../types/models";
import { colors } from "../theme/tokens";

const createPlotlyComponent = (
  factoryModule as unknown as { default: (plotly: unknown) => ComponentType<PlotParams> }
).default;

const Plot = createPlotlyComponent(PlotlyModule);

interface HeatmapProps {
  snrGrid: number[][];
  placement: Placement;
  onCellClick?: (x: number, y: number) => void;
  showColorbar?: boolean;
  showPlacement?: boolean;
  zMin?: number;
  zMax?: number;
  showGridlines?: boolean;
}

export function Heatmap({
  snrGrid,
  placement,
  onCellClick,
  showColorbar = true,
  showPlacement = true,
  zMin,
  zMax,
  showGridlines = false,
}: HeatmapProps) {
  const width = snrGrid[0]?.length ?? 20;
  const height = snrGrid.length ?? 20;
  const xAxis = Array.from({ length: width }, (_, i) => i);
  const yAxis = Array.from({ length: height }, (_, i) => i);

  const onClick = (event: Readonly<Plotly.PlotMouseEvent>) => {
    if (!onCellClick) {
      return;
    }
    const point = event.points?.[0];
    if (!point) {
      return;
    }
    const x = Number(point.x);
    const y = Number(point.y);
    if (Number.isFinite(x) && Number.isFinite(y)) {
      onCellClick(Math.round(x), Math.round(y));
    }
  };

  return (
    <Plot
      data={[
        {
          z: snrGrid,
          x: xAxis,
          y: yAxis,
          type: "heatmap",
          colorscale: "RdYlGn",
          showscale: showColorbar,
          zmin: zMin,
          zmax: zMax,
          hovertemplate: "Cell (%{x}, %{y})<br>SNR %{z:.2f} dB<extra></extra>",
          xgap: showGridlines ? 1 : 0,
          ygap: showGridlines ? 1 : 0,
        },
        ...(showPlacement
          ? [
              {
                x: [placement.x],
                y: [placement.y],
                type: "scatter" as const,
                mode: "markers" as const,
                marker: {
                  size: 16,
                  color: "rgba(0,0,0,0)",
                  line: { color: colors.gold, width: 3 },
                  symbol: "circle",
                },
                hovertemplate: "Placement (%{x}, %{y})<extra></extra>",
              },
            ]
          : []),
      ]}
      layout={{
        autosize: true,
        margin: { l: 8, r: 8, b: 8, t: 8 },
        paper_bgcolor: colors.ivory,
        plot_bgcolor: colors.ivory,
        xaxis: {
          showgrid: false,
          zeroline: false,
          showticklabels: false,
          constrain: "domain",
        },
        yaxis: {
          showgrid: false,
          zeroline: false,
          showticklabels: false,
          scaleanchor: "x",
          scaleratio: 1,
        },
      }}
      config={{
        displaylogo: false,
        responsive: true,
        modeBarButtonsToRemove: ["select2d", "lasso2d"],
      }}
      onClick={onClick}
      style={{ width: "100%", height: "100%", minHeight: 460 }}
      useResizeHandler
    />
  );
}
