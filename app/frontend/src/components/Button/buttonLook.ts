/** Button styling for any element (button, router link, download anchor). */
import { type ButtonSize, type ButtonVariant, components } from "@/config/components";

import { cx } from "../cx";
import { entrySlots, slotStyle } from "../slots";
import styles from "./Button.module.css";

export function buttonLook(variant: ButtonVariant, size: ButtonSize, className?: string) {
  return {
    className: cx(styles.button, className),
    style: slotStyle(
      entrySlots(`--button-${variant}`, components.button.variants[variant]),
      entrySlots(`--button-${size}`, components.button.sizes[size]),
    ),
  };
}
