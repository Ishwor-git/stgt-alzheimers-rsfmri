import type { ComponentProps } from "react";

import type { ButtonSize, ButtonVariant } from "@/config/components";

import { Spinner } from "../Spinner/Spinner";
import { buttonLook } from "./buttonLook";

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
  const look = buttonLook(variant, size, className);
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={look.className}
      style={{ ...look.style, ...style }}
      {...rest}
    >
      {loading && <Spinner size="sm" inheritColor />}
      {children}
    </button>
  );
}
