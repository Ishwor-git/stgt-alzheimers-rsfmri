import { createContext } from "react";

import type { ThemeName } from "@/config/tokens";

import type { ThemeMode } from "./modeStorage";

export interface ThemeContextValue {
  mode: ThemeMode; // what the user chose
  theme: ThemeName; // what is applied
  setMode: (mode: ThemeMode) => void;
}

export const ThemeContext = createContext<ThemeContextValue | null>(null);
