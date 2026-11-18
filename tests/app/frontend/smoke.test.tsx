import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { App } from "@/App";

describe("scaffold", () => {
  it("renders the app from the tests folder outside app/frontend", () => {
    render(<App />);
    expect(screen.getByRole("heading", { name: "STGT Research Dashboard" })).toBeInTheDocument();
  });
});
