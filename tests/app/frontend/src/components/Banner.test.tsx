import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Banner, Card, EmptyState, Spinner } from "@/components";
import { text } from "@/config/text";

describe("Banner", () => {
  it("errors are alerts, disclaimers are notes", () => {
    render(
      <>
        <Banner tone="error" title="Upload failed">
          Too big
        </Banner>
        <Banner tone="disclaimer">{text.disclaimerFallback}</Banner>
      </>,
    );
    expect(screen.getByRole("alert")).toHaveTextContent("Upload failedToo big");
    expect(screen.getByRole("note")).toHaveTextContent(text.disclaimerFallback);
    expect(screen.getByRole("alert").style.getPropertyValue("--slot-bg")).toBe("var(--banner-error-bg)");
  });
});

describe("Card", () => {
  it("is a region named by its title, with actions", () => {
    render(
      <Card title="History" actions={<button>Refresh</button>}>
        body
      </Card>,
    );
    const region = screen.getByRole("region", { name: "History" });
    expect(region).toHaveTextContent("body");
    expect(screen.getByRole("heading", { level: 2, name: "History" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Refresh" })).toBeInTheDocument();
  });
});

describe("EmptyState and Spinner", () => {
  it("render their text", () => {
    render(
      <>
        <EmptyState title="No scans" description="Upload one" action={<button>Upload</button>} />
        <Spinner label="Fetching" />
      </>,
    );
    expect(screen.getByText("No scans")).toBeInTheDocument();
    expect(screen.getByText("Upload one")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Fetching");
  });
});
