/** Atlas + importance -> Niivue connectome (nodes at MNI centroids, report's top edges). */
import type { Connectome } from "@niivue/niivue";

import type { AtlasRoi, TopConnection } from "@/api";
import { brain } from "@/config/brain";

import { NETWORK_ORDER, networkIndex } from "../atlas/networks";
import { IMPORTANCE_CMAP, NETWORK_CMAP } from "./colormaps";

export type NodeColorBy = "importance" | "network";

export interface ConnectomeInput {
  atlas: readonly AtlasRoi[];
  /** Per-ROI importance in [0, 1], indexed by atlas index. */
  roiImportance: readonly number[];
  connections: readonly TopConnection[];
  colorBy: NodeColorBy;
  /** Network codes to show; ROIs (and their edges) outside are hidden. */
  networks: ReadonlySet<string>;
}

const clamp01 = (v: number) => Math.min(1, Math.max(0, Number.isFinite(v) ? v : 0));

export function buildConnectome({ atlas, roiImportance, connections, colorBy, networks }: ConnectomeInput): Connectome {
  const { min, max } = brain.nodeSizeMm;
  const shown = atlas.filter((roi) => networks.has(roi.network));
  const position = new Map(shown.map((roi, i) => [roi.label, i]));
  const nodes = shown.map((roi) => {
    const importance = clamp01(roiImportance[roi.index] ?? 0);
    return {
      name: roi.label,
      x: roi.mni_x,
      y: roi.mni_y,
      z: roi.mni_z,
      colorValue: colorBy === "importance" ? importance : networkIndex(roi.network),
      sizeValue: min + importance * (max - min),
    };
  });
  const edges = connections.flatMap((c) => {
    const first = position.get(c.roi1);
    const second = position.get(c.roi2);
    return first === undefined || second === undefined ? [] : [{ first, second, colorValue: clamp01(c.importance) }];
  });
  return {
    name: "stgt-importance",
    nodeColormap: colorBy === "importance" ? IMPORTANCE_CMAP : NETWORK_CMAP,
    nodeColormapNegative: IMPORTANCE_CMAP,
    nodeMinColor: 0,
    nodeMaxColor: colorBy === "importance" ? 1 : NETWORK_ORDER.length - 1,
    nodeScale: 1,
    edgeColormap: IMPORTANCE_CMAP,
    edgeColormapNegative: IMPORTANCE_CMAP,
    edgeMin: 0,
    edgeMax: 1,
    edgeScale: brain.edgeWidthMm,
    showLegend: false,
    nodes,
    edges,
  };
}
