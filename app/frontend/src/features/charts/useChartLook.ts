import { useMemo } from "react";

import { useTheme } from "@/theme/useTheme";

import { chartLook } from "./chartLook";

/** Chart colours/fonts for the active theme; recomputed when the theme changes. */
export function useChartLook() {
  const { theme } = useTheme();
  return useMemo(() => chartLook(theme), [theme]);
}
