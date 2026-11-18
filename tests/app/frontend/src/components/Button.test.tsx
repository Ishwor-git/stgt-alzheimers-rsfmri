import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { Button } from "@/components";
import { type ButtonSize, type ButtonVariant, components } from "@/config/components";
import { text } from "@/config/text";
import { buildCssVariables } from "@/theme/cssVariables";

const variants = Object.keys(components.button.variants) as ButtonVariant[];
const sizes = Object.keys(components.button.sizes) as ButtonSize[];
const vars = buildCssVariables("light");

describe("Button", () => {
  it.each(variants.flatMap((v) => sizes.map((s) => [v, s] as const)))(
    "%s / %s points its slots at existing config variables",
    (variant, size) => {
      render(
        <Button variant={variant} size={size}>
          Go
        </Button>,
      );
      const style = screen.getByRole("button", { name: "Go" }).style;
      expect(style.getPropertyValue("--slot-bg")).toBe(`var(--button-${variant}-bg)`);
      expect(style.getPropertyValue("--slot-pad-x")).toBe(`var(--button-${size}-pad-x)`);
      for (let i = 0; i < style.length; i++) {
        const value = style.getPropertyValue(style.item(i));
        const target = /var\((--[a-z0-9-]+)\)/.exec(value)?.[1];
        expect(vars, value).toHaveProperty([target!]);
      }
    },
  );

  it("defaults to type=button and fires clicks", () => {
    const onClick = vi.fn();
    render(<Button onClick={onClick}>Go</Button>);
    const button = screen.getByRole("button", { name: "Go" });
    expect(button).toHaveAttribute("type", "button");
    fireEvent.click(button);
    expect(onClick).toHaveBeenCalledOnce();
  });

  it("loading disables the button and announces it", () => {
    const onClick = vi.fn();
    render(
      <Button loading onClick={onClick}>
        Save
      </Button>,
    );
    const button = screen.getByRole("button", { name: /Save/ });
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute("aria-busy", "true");
    expect(screen.getByRole("status")).toHaveTextContent(text.common.loading);
    fireEvent.click(button);
    expect(onClick).not.toHaveBeenCalled();
  });
});
