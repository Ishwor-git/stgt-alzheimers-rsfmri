/**
 * Runtime styling from components.ts: a component's CSS reads generic
 * --slot-* variables, and these helpers point them at the chosen
 * variant/size/tone variables. New config entries need no CSS change.
 */
import type { CSSProperties } from "react";

import { kebab, TONE_SLOTS } from "@/theme/cssVariables";

type Slots = Record<string, string>;

/** {padX: ...} under --button-md -> {"--slot-pad-x": "var(--button-md-pad-x)"} */
export function entrySlots(prefix: string, entry: object): Slots {
  return Object.fromEntries(
    Object.keys(entry).map((key) => [`--slot-${kebab(key)}`, `var(${prefix}-${kebab(key)})`]),
  );
}

/** Tone -> {"--slot-bg": "var(--badge-done-bg)", ...text, border}. */
export function toneSlots(prefix: string, tone: string): Slots {
  return Object.fromEntries(TONE_SLOTS.map((slot) => [`--slot-${slot}`, `var(${prefix}-${tone}-${slot})`]));
}

export function slotStyle(...parts: Slots[]): CSSProperties {
  return Object.assign({}, ...parts) as CSSProperties;
}
