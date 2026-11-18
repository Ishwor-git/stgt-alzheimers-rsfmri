import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import type { ButtonSize, ButtonVariant } from "@/config/components";

import { buttonLook } from "../Button/buttonLook";

interface ButtonLinkProps {
  to: string;
  variant?: ButtonVariant;
  size?: ButtonSize;
  /** Plain <a download> for files served by the backend (e.g. the PDF report). */
  download?: boolean;
  children: ReactNode;
}

/** A link that looks like a Button: navigation stays a link for assistive tech. */
export function ButtonLink({ to, variant = "secondary", size = "md", download = false, children }: ButtonLinkProps) {
  const look = buttonLook(variant, size);
  return download ? (
    <a href={to} download {...look}>
      {children}
    </a>
  ) : (
    <Link to={to} {...look}>
      {children}
    </Link>
  );
}
