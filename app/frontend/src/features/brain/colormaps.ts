/** Niivue colormaps built from the palette (no colour values here). */
import type { Niivue } from "@niivue/niivue";
import { rgb } from "culori";

import { palette } from "@/config/palette";

import { NETWORK_ORDER } from "../atlas/networks";

/** Niivue.addColormap's argument type (not exported by the package itself). */
export type ColorMap = Parameters<Niivue["addColormap"]>[1];

export const IMPORTANCE_CMAP = "stgtImportance";
export const NETWORK_CMAP = "stgtNetwork";

function rgb255(hex: string): [number, number, number] {
  const c = rgb(hex);
  if (!c) throw new Error(`Invalid colour ${hex}`);
  const to255 = (v: number) => Math.round(Math.min(1, Math.max(0, v)) * 255);
  return [to255(c.r), to255(c.g), to255(c.b)];
}

/** Evenly spaced stops over Niivue's 0..255 index range. */
export function rampColormap(stops: readonly string[]): ColorMap {
  const channels = stops.map(rgb255);
  const last = Math.max(1, stops.length - 1);
  return {
    R: channels.map((c) => c[0]),
    G: channels.map((c) => c[1]),
    B: channels.map((c) => c[2]),
    A: stops.map(() => 255),
    I: stops.map((_, i) => Math.round((i * 255) / last)),
  };
}

export const importanceColormap = () => rampColormap(palette.importance);
/** Node colour value = network index, so each index lands exactly on its stop. */
export const networkColormap = () => rampColormap(NETWORK_ORDER.map((n) => palette.networks[n]));

/** Hex colour role -> Niivue backColor [r, g, b, a] in 0..1. */
export function backColor(hex: string): [number, number, number, number] {
  const [r, g, b] = rgb255(hex);
  return [r / 255, g / 255, b / 255, 1];
}
