/**
 * Niivue 3D view: the MNI152 template (translucent) with one node per ROI at its
 * MNI centroid, sized and coloured by importance (or network), and the report's
 * strongest connections as edges. Loaded lazily (Niivue is large).
 */
import { Niivue } from "@niivue/niivue";
import { type CSSProperties, useEffect, useMemo, useRef, useState } from "react";

import type { AtlasRoi, TopConnection } from "@/api";
import { Banner, SegmentedControl } from "@/components";
import { brain } from "@/config/brain";
import { text } from "@/config/text";
import { kebab } from "@/theme/cssVariables";
import { resolveColors } from "@/theme/derive";
import { useTheme } from "@/theme/useTheme";

import { NETWORK_ORDER, networkNames } from "../atlas/networks";
import styles from "./BrainView.module.css";
import { backColor, IMPORTANCE_CMAP, importanceColormap, NETWORK_CMAP, networkColormap } from "./colormaps";
import { buildConnectome, type NodeColorBy } from "./connectome";

export interface BrainViewProps {
  atlas: readonly AtlasRoi[];
  roiImportance: readonly number[];
  connections: readonly TopConnection[];
}

const COLOR_OPTIONS = [
  { value: "importance", label: text.brain.byImportance },
  { value: "network", label: text.brain.byNetwork },
] as const satisfies ReadonlyArray<{ value: NodeColorBy; label: string }>;

const swatch = (code: string) => ({ "--slot-color": `var(--color-network-${kebab(code)})` }) as CSSProperties;

export default function BrainView({ atlas, roiImportance, connections }: BrainViewProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const viewerRef = useRef<Niivue | null>(null);
  const [ready, setReady] = useState(false);
  const [unavailable, setUnavailable] = useState(false);
  const [colorBy, setColorBy] = useState<NodeColorBy>(brain.nodeColorBy);
  const [networks, setNetworks] = useState<ReadonlySet<string>>(() => new Set(NETWORK_ORDER));
  const { theme } = useTheme();
  const background = useMemo(() => {
    const hex = resolveColors(theme)[brain.background];
    if (!hex) throw new Error(`brain.ts: unknown colour role "${brain.background}"`);
    return backColor(hex);
  }, [theme]);
  const names = useMemo(() => networkNames(atlas), [atlas]);
  const present = useMemo(() => NETWORK_ORDER.filter((code) => names.has(code)), [names]);

  // Create the viewer once per canvas; WebGL 2 missing -> show a notice instead.
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    let cancelled = false;
    const viewer = new Niivue({ show3Dcrosshair: false, isOrientCube: false, loadingText: text.common.loading });
    (async () => {
      try {
        await viewer.attachToCanvas(canvas);
        if (cancelled) return;
        viewer.addColormap(IMPORTANCE_CMAP, importanceColormap());
        viewer.addColormap(NETWORK_CMAP, networkColormap());
        viewer.setSliceType(viewer.sliceTypeRender);
        viewer.setRenderAzimuthElevation(brain.camera.azimuth, brain.camera.elevation);
        await viewer.loadVolumes([
          { url: brain.templateUrl, colormap: brain.templateColormap, opacity: brain.templateOpacity },
        ]);
        if (cancelled) return;
        viewerRef.current = viewer;
        setReady(true);
      } catch {
        if (!cancelled) setUnavailable(true);
      }
    })();
    return () => {
      cancelled = true;
      viewerRef.current = null;
      setReady(false);
      viewer.cleanup();
    };
  }, []);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!ready || !viewer) return;
    viewer.loadConnectome(buildConnectome({ atlas, roiImportance, connections, colorBy, networks }));
  }, [ready, atlas, roiImportance, connections, colorBy, networks]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!ready || !viewer) return;
    viewer.opts.backColor = background;
    viewer.drawScene();
  }, [ready, background]);

  const toggle = (code: string) =>
    setNetworks((current) => {
      const next = new Set(current);
      if (next.has(code)) next.delete(code);
      else next.add(code);
      return next;
    });

  if (unavailable) return <Banner tone="info">{text.brain.unavailable}</Banner>;

  return (
    <div className={styles.root}>
      <div className={styles.controls}>
        <SegmentedControl label={text.brain.colorBy} options={COLOR_OPTIONS} value={colorBy} onChange={setColorBy} />
        {colorBy === "importance" && (
          <span className={styles.ramp}>
            {text.brain.low}
            <span className={styles.rampBar} aria-hidden="true" />
            {text.brain.high}
          </span>
        )}
      </div>
      <canvas ref={canvasRef} className={styles.canvas} role="img" aria-label={text.brain.label} />
      <p className={styles.help}>{text.brain.help}</p>
      <fieldset className={styles.networks}>
        <legend>{text.brain.networks}</legend>
        {present.map((code) => (
          <label key={code} className={styles.network}>
            <input type="checkbox" checked={networks.has(code)} onChange={() => toggle(code)} />
            <span className={styles.swatch} style={swatch(code)} aria-hidden="true" />
            {names.get(code)}
          </label>
        ))}
      </fieldset>
    </div>
  );
}
