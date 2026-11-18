/** Viewport width -> breakpoint name (from tokens.breakpoints, mobile first). */
import { breakpoints } from "@/config/tokens";

export type ViewportName = "xs" | keyof typeof breakpoints;

const ORDERED = (Object.entries(breakpoints) as Array<[keyof typeof breakpoints, number]>).sort(
  ([, a], [, b]) => a - b,
);

export function viewportFor(width: number): ViewportName {
  let name: ViewportName = "xs";
  for (const [bp, min] of ORDERED) if (width >= min) name = bp;
  return name;
}
