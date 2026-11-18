import { fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { text } from "@/config/text";
import { formatId } from "@/utils/format";

import { health, scan, uploaded } from "./apiFixtures";
import { mockApi, renderApp, reply } from "./renderApp";

afterEach(() => vi.unstubAllGlobals());

const npz = new File(["x"], "scan.npz");

function dropFile(file: File) {
  fireEvent.drop(screen.getByRole("button", { name: text.fileDrop.prompt }), { dataTransfer: { files: [file] } });
}
const submit = () => screen.getByRole("button", { name: text.upload.submit });
const labelInput = () => screen.getByLabelText(text.upload.subjectLabel);

describe("UploadPage", () => {
  it("uploads with a label and opens the scan, listing duplicates", async () => {
    const api = mockApi({
      "GET /health": health(),
      "POST /scans": reply(uploaded(9, [4]), 201),
      "GET /scans/9": scan(9),
      "GET /scans/9/predictions": [],
    });
    renderApp("/upload");
    expect(submit()).toBeDisabled();
    dropFile(npz);
    fireEvent.change(labelInput(), { target: { value: "sub-001" } });
    fireEvent.click(submit());

    expect(await screen.findByText(text.upload.uploaded)).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: `${text.scanFields.id} ${formatId(9)}` })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: formatId(4) })).toHaveAttribute("href", "/scans/4");
    const post = api.mock.calls.find(([, init]) => init?.method === "POST")!;
    const form = post[1]!.body as FormData;
    expect(form.get("subject_label")).toBe("sub-001");
    expect((form.get("file") as File).name).toBe("scan.npz");
  });

  it("blocks labels the backend would reject", () => {
    mockApi({ "GET /health": health() });
    renderApp("/upload");
    dropFile(npz);
    fireEvent.change(labelInput(), { target: { value: "John Smith" } });
    expect(labelInput()).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByText(text.upload.subjectInvalid)).toBeInTheDocument();
    expect(submit()).toBeDisabled();
  });

  it("shows file-type rejections and backend errors", async () => {
    mockApi({ "GET /health": health(), "POST /scans": reply({ detail: "File exceeds 50 MB" }, 413) });
    renderApp("/upload");
    dropFile(new File(["x"], "scan.nii"));
    expect(screen.getByRole("alert")).toHaveTextContent(text.fileDrop.wrongType);
    dropFile(npz);
    fireEvent.click(submit());
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("File exceeds 50 MB"));
  });
});
