/** Network order and grouping, following the order of palette.networks. */
import type { AtlasRoi } from "@/api";
import { palette } from "@/config/palette";

export type NetworkCode = keyof typeof palette.networks;

export const NETWORK_ORDER = Object.keys(palette.networks) as NetworkCode[];

/** Position of a network in NETWORK_ORDER; unknown networks sort last. */
export function networkIndex(code: string): number {
  const i = NETWORK_ORDER.indexOf(code as NetworkCode);
  return i === -1 ? NETWORK_ORDER.length : i;
}

/** ROIs grouped by network (palette order), atlas order within a network. */
export function orderByNetwork(atlas: readonly AtlasRoi[]): AtlasRoi[] {
  return [...atlas].sort((a, b) => networkIndex(a.network) - networkIndex(b.network) || a.index - b.index);
}

/** Network code -> full name, as provided by the atlas. */
export function networkNames(atlas: readonly AtlasRoi[]): Map<string, string> {
  return new Map(atlas.map((r) => [r.network, r.network_full_name]));
}
