import { createContext } from "react";

import type { ViewportName } from "./viewport";

export const ViewportContext = createContext<ViewportName | null>(null);
