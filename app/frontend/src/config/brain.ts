/** Niivue 3D brain view: template, node/edge sizing, colouring and camera. */
export const brain = {
  /** Served from public/brain/ (see its README for source and licence). */
  templateUrl: "/brain/tpl-MNI152NLin2009cAsym_res-01_desc-brain_T1w.nii.gz",
  templateColormap: "gray",
  /** Translucent so ROI nodes inside the brain stay visible. */
  templateOpacity: 0.3,
  /** Colour role (tokens.ts) used as the canvas background. */
  background: "surfaceSunken",
  /** Node radius in mm, scaled linearly by ROI importance. */
  nodeSizeMm: { min: 1.5, max: 6 },
  /** Initial node colouring; the user can switch in the view. */
  nodeColorBy: "importance" as "importance" | "network",
  /** Edge radius in mm at importance 1 (edges are the report's top connections). */
  edgeWidthMm: 1.2,
  camera: { azimuth: 110, elevation: 15 },
} as const;
