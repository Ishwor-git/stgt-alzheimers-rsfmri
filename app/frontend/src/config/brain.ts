/** Niivue 3D brain view settings (used in F6). */
export const brain = {
  templateUrl: "/brain/mni152_t1.nii.gz",
  background: "bg",
  nodeSizeMm: { min: 1.5, max: 6 },
  nodeColorBy: "importance" as "importance" | "network",
  edges: { count: 10, widthMm: 1.2 },
  camera: { azimuth: 110, elevation: 15 },
} as const;
