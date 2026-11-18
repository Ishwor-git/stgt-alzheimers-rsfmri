import type { ReactNode } from "react";

import type { BannerTone } from "@/config/components";

import { slotStyle, toneSlots } from "../slots";
import styles from "./Banner.module.css";

interface BannerProps {
  tone: BannerTone;
  title?: ReactNode;
  children: ReactNode;
}

/** Errors are announced (role=alert); disclaimer/info are static notes. */
export function Banner({ tone, title, children }: BannerProps) {
  return (
    <div
      role={tone === "error" ? "alert" : "note"}
      className={styles.banner}
      style={slotStyle(toneSlots("--banner", tone))}
    >
      {title && <strong className={styles.title}>{title}</strong>}
      <div>{children}</div>
    </div>
  );
}
