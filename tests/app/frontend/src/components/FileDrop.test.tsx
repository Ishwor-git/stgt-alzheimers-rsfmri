import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { FileDrop } from "@/components";
import { text } from "@/config/text";

const npz = new File(["x"], "scan.NPZ");
const txt = new File(["x"], "notes.txt");

function setup(disabled = false) {
  const onFile = vi.fn();
  const onReject = vi.fn();
  const { container } = render(
    <FileDrop accept={[".npz"]} onFile={onFile} onReject={onReject} hint="Max 50 MB" disabled={disabled} />,
  );
  const zone = screen.getByRole("button", { name: text.fileDrop.prompt });
  const input = container.querySelector<HTMLInputElement>('input[type="file"]')!;
  return { onFile, onReject, zone, input };
}

afterEach(() => vi.restoreAllMocks());

describe("FileDrop", () => {
  it("accepts a dropped file with an allowed extension (any case)", () => {
    const { onFile, onReject, zone } = setup();
    fireEvent.drop(zone, { dataTransfer: { files: [npz] } });
    expect(onFile).toHaveBeenCalledWith(npz);
    expect(onReject).not.toHaveBeenCalled();
  });

  it("rejects other extensions with a reason", () => {
    const { onFile, onReject, zone } = setup();
    fireEvent.drop(zone, { dataTransfer: { files: [txt] } });
    expect(onFile).not.toHaveBeenCalled();
    expect(onReject).toHaveBeenCalledWith(txt, `${text.fileDrop.wrongType} .npz`);
  });

  it("opens the picker with Enter/Space and takes the chosen file", () => {
    const click = vi.spyOn(HTMLInputElement.prototype, "click").mockImplementation(() => {});
    const { onFile, zone, input } = setup();
    expect(zone).toHaveAccessibleDescription("Max 50 MB");
    fireEvent.keyDown(zone, { key: "Enter" });
    fireEvent.keyDown(zone, { key: " " });
    expect(click).toHaveBeenCalledTimes(2);
    fireEvent.change(input, { target: { files: [npz] } });
    expect(onFile).toHaveBeenCalledWith(npz);
  });

  it("does nothing while disabled", () => {
    const click = vi.spyOn(HTMLInputElement.prototype, "click").mockImplementation(() => {});
    const { onFile, zone } = setup(true);
    fireEvent.keyDown(zone, { key: "Enter" });
    fireEvent.drop(zone, { dataTransfer: { files: [npz] } });
    expect(click).not.toHaveBeenCalled();
    expect(onFile).not.toHaveBeenCalled();
  });
});
