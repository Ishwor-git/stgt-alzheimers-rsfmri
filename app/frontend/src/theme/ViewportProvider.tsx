/**
 * Tracks the viewport breakpoint and writes it as <html data-viewport="...">,
 * so CSS can do :root[data-viewport="xs"] .x {} without hard-coded widths.
 */
import { type ReactNode, useEffect, useLayoutEffect, useState } from "react";

import { viewportFor } from "./viewport";
import { ViewportContext } from "./viewportContext";

export function ViewportProvider({ children }: { children: ReactNode }) {
  const [name, setName] = useState(() => viewportFor(window.innerWidth));

  useEffect(() => {
    const onResize = () => setName(viewportFor(window.innerWidth));
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  useLayoutEffect(() => {
    document.documentElement.dataset.viewport = name;
  }, [name]);

  return <ViewportContext.Provider value={name}>{children}</ViewportContext.Provider>;
}
