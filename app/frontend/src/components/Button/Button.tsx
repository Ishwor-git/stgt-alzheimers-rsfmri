import type { ComponentProps } from "react";

import { type ButtonSize, type ButtonVariant, components } from "@/config/components";

import { cx } from "../cx";
import { entrySlots, slotStyle } from "../slots";
import { Spinner } from "../Spinner/Spinner";
import styles from "./Button.module.css";

type ButtonProps = ComponentProps<"button"> & {
  variant?: ButtonVariant;
  size?: ButtonSize;
  /** Shows a spinner and blocks clicks while an action runs. */
  loading?: boolean;
};

export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  disabled,
  type = "button",
  className,
  style,
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={cx(styles.button, className)}
      style={{
        ...slotStyle(
          entrySlots(`--button-${variant}`, components.button.variants[variant]),
          entrySlots(`--button-${size}`, components.button.sizes[size]),
        ),
        ...style,
      }}
      {...rest}
    >
      {loading && <Spinner size="sm" inheritColor />}
      {children}
    </button>
  );
}
