import { useContext } from "react";

import type { ViewportName } from "./viewport";
import { ViewportContext } from "./viewportContext";

export function useViewport(): ViewportName {
  const value = useContext(ViewportContext);
  if (!value) throw new Error("useViewport must be used inside <ViewportProvider>");
  return value;
}
