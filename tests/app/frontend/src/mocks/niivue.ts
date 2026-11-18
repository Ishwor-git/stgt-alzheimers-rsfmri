/** Stand-in for "@niivue/niivue" (jsdom has no WebGL 2): records viewer calls. */
import { vi } from "vitest";

export class Niivue {
  static instances: Niivue[] = [];
  static failAttach = false;

  readonly options: unknown;
  readonly opts: { backColor: number[] } = { backColor: [0, 0, 0, 1] };
  readonly sliceTypeRender = 4;
  readonly attachToCanvas = vi.fn(async () => {
    if (Niivue.failAttach) throw new Error("WebGL 2 not supported");
    return this;
  });
  readonly addColormap = vi.fn();
  readonly setSliceType = vi.fn();
  readonly setRenderAzimuthElevation = vi.fn();
  readonly loadVolumes = vi.fn(async () => this);
  readonly loadConnectome = vi.fn();
  readonly drawScene = vi.fn();
  readonly cleanup = vi.fn();

  constructor(options?: unknown) {
    this.options = options;
    Niivue.instances.push(this);
  }

  static reset() {
    Niivue.instances = [];
    Niivue.failAttach = false;
  }
}
