/** Display formatting; options from appConfig.format, units from text.common. */
import { appConfig } from "@/config/app";
import { text } from "@/config/text";

const dateTime = new Intl.DateTimeFormat(undefined, appConfig.format.dateTime);
const percent = new Intl.NumberFormat(undefined, {
  style: "percent",
  minimumFractionDigits: appConfig.format.percentDigits,
  maximumFractionDigits: appConfig.format.percentDigits,
});

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return text.common.none;
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? text.common.none : dateTime.format(date);
}

/** 0.5123 -> "51.2%" */
export function formatPercent(value: number | null | undefined): string {
  return value == null ? text.common.none : percent.format(value);
}

/** Importance/score in [0, 1] -> "0.87" */
export function formatScore(value: number | null | undefined): string {
  return value == null ? text.common.none : value.toFixed(appConfig.format.scoreDigits);
}

/** Small diagnostic values -> 3 significant digits, e.g. "0.000123" */
export function formatPrecise(value: number | null | undefined): string {
  return value == null ? text.common.none : String(Number(value.toPrecision(appConfig.format.preciseDigits)));
}

/** 420 -> "7 min 0 s", 45 -> "45 s", 2.5 -> "2.5 s" */
export function formatSeconds(seconds: number | null | undefined): string {
  if (seconds == null) return text.common.none;
  const { minutes: min, seconds: s } = text.common;
  if (seconds < 60) return `${Number(seconds.toFixed(1))} ${s}`;
  const whole = Math.round(seconds);
  return `${Math.floor(whole / 60)} ${min} ${whole % 60} ${s}`;
}

/** Record id as shown in the UI: 12 -> "#12" */
export function formatId(id: number): string {
  return `${text.common.idPrefix}${id}`;
}

export function orNone(value: string | number | null | undefined): string {
  return value == null || value === "" ? text.common.none : String(value);
}
