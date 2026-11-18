import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Input } from "@/components";

describe("Input", () => {
  it("links the label and hint", () => {
    render(<Input label="Subject label" hint="Pseudonymous only" />);
    const input = screen.getByLabelText("Subject label");
    expect(input).not.toHaveAttribute("aria-invalid");
    expect(input).toHaveAccessibleDescription("Pseudonymous only");
  });

  it("marks errors as invalid and describes them", () => {
    render(<Input label="Subject label" hint="Pseudonymous only" error="Invalid characters" />);
    const input = screen.getByLabelText("Subject label");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription("Pseudonymous only Invalid characters");
  });
});
