/** Remembered theme choice (per viewer). Storage may be blocked: never throw. */
import { appConfig } from "@/config/app";

export type ThemeMode = "system" | "light" | "dark";
const MODES: readonly ThemeMode[] = ["system", "light", "dark"];

export function readStoredMode(): ThemeMode {
  try {
    const value = window.localStorage.getItem(appConfig.themeStorageKey);
    return MODES.includes(value as ThemeMode) ? (value as ThemeMode) : "system";
  } catch {
    return "system";
  }
}

export function writeStoredMode(mode: ThemeMode): void {
  try {
    window.localStorage.setItem(appConfig.themeStorageKey, mode);
  } catch {
    // private mode / blocked storage: the choice just isn't remembered
  }
}
