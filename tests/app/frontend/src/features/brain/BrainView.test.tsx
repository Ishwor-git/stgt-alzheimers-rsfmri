import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { brain } from "@/config/brain";
import { text } from "@/config/text";
import BrainView from "@/features/brain/BrainView";
import { IMPORTANCE_CMAP, NETWORK_CMAP } from "@/features/brain/colormaps";
import { ThemeProvider } from "@/theme/ThemeProvider";

import { Niivue } from "../../mocks/niivue";
import { atlas } from "../../pages/apiFixtures";

vi.mock("@niivue/niivue", () => import("../../mocks/niivue"));

afterEach(() => {
  Niivue.reset();
  window.localStorage.clear();
});

const connections = [{ roi1: "LH_Default_pCunPCC_1", roi2: "HIP-rh", importance: 1 }];

function renderView() {
  render(
    <ThemeProvider>
      <BrainView atlas={atlas} roiImportance={[0.1, 1, 0.8, 0]} connections={connections} />
    </ThemeProvider>,
  );
}

const viewer = () => Niivue.instances.at(-1)!;
const lastConnectome = () => viewer().loadConnectome.mock.calls.at(-1)![0];

describe("BrainView", () => {
  it("loads the template, registers palette colormaps and draws the connectome", async () => {
    renderView();
    await vi.waitFor(() => expect(viewer().loadConnectome).toHaveBeenCalled());
    expect(viewer().loadVolumes).toHaveBeenCalledWith([
      { url: brain.templateUrl, colormap: brain.templateColormap, opacity: brain.templateOpacity },
    ]);
    expect(viewer().addColormap.mock.calls.map((c) => c[0])).toEqual([IMPORTANCE_CMAP, NETWORK_CMAP]);
    expect(viewer().setRenderAzimuthElevation).toHaveBeenCalledWith(brain.camera.azimuth, brain.camera.elevation);
    expect(lastConnectome().nodes).toHaveLength(4);
    expect(lastConnectome().edges).toHaveLength(1);
    expect(viewer().opts.backColor).toHaveLength(4);
  });

  it("filters networks and switches colouring", async () => {
    renderView();
    await vi.waitFor(() => expect(viewer().loadConnectome).toHaveBeenCalled());
    const filters = screen.getByRole("group", { name: text.brain.networks });
    expect(within(filters).getAllByRole("checkbox").map((c) => c.parentElement?.textContent)).toEqual([
      "Visual",
      "Default Mode",
      "Subcortex",
    ]);
    act(() => fireEvent.click(within(filters).getByRole("checkbox", { name: "Subcortex" })));
    expect(lastConnectome().nodes).toHaveLength(3);
    expect(lastConnectome().edges).toHaveLength(0);

    const colorBy = screen.getByRole("group", { name: text.brain.colorBy });
    act(() => fireEvent.click(within(colorBy).getByRole("button", { name: text.brain.byNetwork })));
    expect(lastConnectome().nodeColormap).toBe(NETWORK_CMAP);
  });

  it("shows a notice instead of the canvas without WebGL 2", async () => {
    Niivue.failAttach = true;
    renderView();
    expect(await screen.findByRole("note")).toHaveTextContent(text.brain.unavailable);
    expect(screen.queryByRole("img", { name: text.brain.label })).not.toBeInTheDocument();
  });

  it("releases the viewer on unmount", async () => {
    render(
      <ThemeProvider>
        <BrainView atlas={atlas} roiImportance={[0, 0, 0, 0]} connections={[]} />
      </ThemeProvider>,
    ).unmount();
    expect(viewer().cleanup).toHaveBeenCalled();
  });
});
