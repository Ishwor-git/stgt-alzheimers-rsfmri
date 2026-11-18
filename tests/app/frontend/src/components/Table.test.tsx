import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { type Column, Table } from "@/components";
import { text } from "@/config/text";

interface Row {
  id: string;
  label: string;
  volumes: number;
}
const columns: Column<Row>[] = [
  { key: "label", header: "Label", cell: (r) => r.label },
  { key: "volumes", header: "Volumes", cell: (r) => r.volumes, align: "end" },
];
const rows: Row[] = [
  { id: "a", label: "subject-01", volumes: 140 },
  { id: "b", label: "subject-02", volumes: 197 },
];

describe("Table", () => {
  it("renders headers and cells", () => {
    render(<Table label="Scans" columns={columns} rows={rows} rowKey={(r) => r.id} />);
    const table = screen.getByRole("table", { name: "Scans" });
    expect(within(table).getAllByRole("columnheader").map((h) => h.textContent)).toEqual(["Label", "Volumes"]);
    expect(within(table).getByRole("cell", { name: "subject-02" })).toBeInTheDocument();
    expect(within(table).getAllByRole("row")).toHaveLength(3);
  });

  it("wraps the table in a named, keyboard-scrollable region", () => {
    render(<Table label="Scans" columns={columns} rows={rows} rowKey={(r) => r.id} />);
    const region = screen.getByRole("region", { name: "Scans" });
    expect(region).toHaveAttribute("tabindex", "0");
    expect(within(region).getByRole("table", { name: "Scans" })).toBeInTheDocument();
  });

  it("shows the empty message when there are no rows", () => {
    render(<Table label="Scans" columns={columns} rows={[]} rowKey={(r) => r.id} />);
    expect(screen.getByRole("cell", { name: text.common.empty })).toBeInTheDocument();
  });

  it("row clicks work by mouse and Enter", () => {
    const onRowClick = vi.fn();
    render(<Table label="Scans" columns={columns} rows={rows} rowKey={(r) => r.id} onRowClick={onRowClick} />);
    const [, first, second] = screen.getAllByRole("row");
    fireEvent.click(first!);
    fireEvent.keyDown(second!, { key: "Enter" });
    expect(onRowClick.mock.calls).toEqual([[rows[0]], [rows[1]]]);
    expect(second).toHaveAttribute("tabindex", "0");
  });
});
