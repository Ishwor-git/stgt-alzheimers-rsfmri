import type { ReactNode } from "react";

import type { BadgeTone } from "@/config/components";

import { slotStyle, toneSlots } from "../slots";
import styles from "./Badge.module.css";

export function Badge({ tone = "neutral", children }: { tone?: BadgeTone; children: ReactNode }) {
  return (
    <span className={styles.badge} style={slotStyle(toneSlots("--badge", tone))}>
      {children}
    </span>
  );
}
