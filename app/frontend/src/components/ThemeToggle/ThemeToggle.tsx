import { text } from "@/config/text";
import type { ThemeMode } from "@/theme/modeStorage";
import { useTheme } from "@/theme/useTheme";

import styles from "./ThemeToggle.module.css";

const MODES = ["system", "light", "dark"] as const satisfies readonly ThemeMode[];

export function ThemeToggle() {
  const { mode, setMode } = useTheme();
  return (
    <div role="group" aria-label={text.theme.label} className={styles.group}>
      {MODES.map((m) => (
        <button
          key={m}
          type="button"
          aria-pressed={mode === m}
          className={styles.option}
          onClick={() => setMode(m)}
        >
          {text.theme[m]}
        </button>
      ))}
    </div>
  );
}
