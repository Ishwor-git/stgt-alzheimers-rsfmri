/**
 * charts.ts resolved for one theme. Canvas charts cannot read CSS variables,
 * so colours are resolved to hex and rem sizes to pixels here.
 */
import { charts } from "@/config/charts";
import { palette } from "@/config/palette";
import { font, fontSize, space, type ThemeName } from "@/config/tokens";
import { resolveColors } from "@/theme/derive";

export interface ChartLook {
  fontFamily: string;
  fontSize: number;
  gap: number;
  text: string;
  title: string;
  axisLine: string;
  splitLine: string;
  tooltipBg: string;
  tooltipText: string;
  tooltipBorder: string;
  predicted: string;
  other: string;
  windowBar: string;
  importance: readonly string[];
}

const DEFAULT_ROOT_PX = 16;

function rootPx(): number {
  if (typeof document === "undefined") return DEFAULT_ROOT_PX;
  const px = Number.parseFloat(getComputedStyle(document.documentElement).fontSize);
  return Number.isFinite(px) && px > 0 ? px : DEFAULT_ROOT_PX;
}

/** "0.75rem" -> 12 (at a 16px root). */
export function remToPx(value: string, root = rootPx()): number {
  return Number.parseFloat(value) * root;
}

export function chartLook(theme: ThemeName): ChartLook {
  const colors = resolveColors(theme);
  const role = (name: string): string => {
    const value = colors[name];
    if (!value) throw new Error(`charts.ts: unknown colour role "${name}"`);
    return value;
  };
  return {
    fontFamily: font[charts.fontFamily],
    fontSize: remToPx(fontSize[charts.fontSize]),
    gap: remToPx(space.sm),
    text: role(charts.text),
    title: role(charts.title),
    axisLine: role(charts.axisLine),
    splitLine: role(charts.splitLine),
    tooltipBg: role(charts.tooltipBg),
    tooltipText: role(charts.tooltipText),
    tooltipBorder: role(charts.tooltipBorder),
    predicted: role(charts.predictedClass),
    other: role(charts.otherClass),
    windowBar: role(charts.windowBar),
    importance: palette.importance,
  };
}

/** Option parts every chart shares: fonts, tooltip, accessibility. */
export function baseOption(look: ChartLook, description: string) {
  return {
    aria: { enabled: true, label: { description } },
    textStyle: { fontFamily: look.fontFamily, fontSize: look.fontSize, color: look.text },
    tooltip: {
      backgroundColor: look.tooltipBg,
      borderColor: look.tooltipBorder,
      textStyle: { color: look.tooltipText, fontFamily: look.fontFamily, fontSize: look.fontSize },
    },
    animation: false,
  };
}

export function axisStyle(look: ChartLook) {
  return {
    axisLine: { lineStyle: { color: look.axisLine } },
    axisTick: { lineStyle: { color: look.axisLine } },
    axisLabel: { color: look.text, fontSize: look.fontSize },
    splitLine: { lineStyle: { color: look.splitLine } },
  };
}
