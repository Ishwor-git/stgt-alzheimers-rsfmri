import { text } from "@/config/text";
import type { ThemeMode } from "@/theme/modeStorage";
import { useTheme } from "@/theme/useTheme";

import { SegmentedControl } from "../SegmentedControl/SegmentedControl";

const MODES = ["system", "light", "dark"] as const satisfies readonly ThemeMode[];
const OPTIONS = MODES.map((m) => ({ value: m, label: text.theme[m] }));

export function ThemeToggle() {
  const { mode, setMode } = useTheme();
  return <SegmentedControl label={text.theme.label} options={OPTIONS} value={mode} onChange={setMode} />;
}
