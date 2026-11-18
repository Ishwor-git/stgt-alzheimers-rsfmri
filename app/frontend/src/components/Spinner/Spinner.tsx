import { components, type SpinnerSize } from "@/config/components";
import { text } from "@/config/text";

import { cx } from "../cx";
import { entrySlots, slotStyle } from "../slots";
import { VisuallyHidden } from "../VisuallyHidden/VisuallyHidden";
import styles from "./Spinner.module.css";

interface SpinnerProps {
  size?: SpinnerSize;
  label?: string;
  /** Use the surrounding text colour (e.g. inside a Button). */
  inheritColor?: boolean;
}

export function Spinner({ size = "md", label = text.common.loading, inheritColor = false }: SpinnerProps) {
  return (
    <span role="status" className={styles.root}>
      <span
        aria-hidden="true"
        className={cx(styles.spinner, inheritColor && styles.inherit)}
        style={slotStyle(entrySlots(`--spinner-${size}`, components.spinner.sizes[size]))}
      />
      <VisuallyHidden>{label}</VisuallyHidden>
    </span>
  );
}
