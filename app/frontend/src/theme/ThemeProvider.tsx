/**
 * Applies the theme: resolves system/light/dark, writes the CSS variables of
 * cssVariables.ts on <html> before paint, and exposes the mode switch.
 */
import { type ReactNode, useCallback, useEffect, useLayoutEffect, useMemo, useState } from "react";

import type { ThemeName } from "@/config/tokens";

import { buildCssVariables } from "./cssVariables";
import { readStoredMode, type ThemeMode, writeStoredMode } from "./modeStorage";
import { ThemeContext } from "./themeContext";

const DARK_QUERY = "(prefers-color-scheme: dark)";

function systemPrefersDark(): boolean {
  return typeof window.matchMedia === "function" && window.matchMedia(DARK_QUERY).matches;
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [mode, setModeState] = useState<ThemeMode>(readStoredMode);
  const [systemDark, setSystemDark] = useState<boolean>(systemPrefersDark);

  useEffect(() => {
    if (typeof window.matchMedia !== "function") return;
    const query = window.matchMedia(DARK_QUERY);
    const onChange = (event: MediaQueryListEvent) => setSystemDark(event.matches);
    query.addEventListener("change", onChange);
    return () => query.removeEventListener("change", onChange);
  }, []);

  const theme: ThemeName = mode === "system" ? (systemDark ? "dark" : "light") : mode;
  const variables = useMemo(() => buildCssVariables(theme), [theme]);

  useLayoutEffect(() => {
    const root = document.documentElement;
    for (const [name, value] of Object.entries(variables)) root.style.setProperty(name, value);
    root.dataset.theme = theme;
    root.style.colorScheme = theme;
  }, [variables, theme]);

  const setMode = useCallback((next: ThemeMode) => {
    setModeState(next);
    writeStoredMode(next);
  }, []);

  const value = useMemo(() => ({ mode, theme, setMode }), [mode, theme, setMode]);
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}
