import { Outlet, useLocation } from "react-router-dom";

import { useHealth } from "@/api";
import { AppLayout, ErrorBoundary } from "@/components";
import { ModelStatus } from "@/features/modelStatus/ModelStatus";

/**
 * App frame for every route: header with model status, the backend's disclaimer.
 * A page that fails to render shows an error banner; navigating away clears it.
 */
export function RootLayout() {
  const health = useHealth();
  const { pathname } = useLocation();
  return (
    <AppLayout status={<ModelStatus />} disclaimer={health.data?.disclaimer}>
      <ErrorBoundary resetKey={pathname}>
        <Outlet />
      </ErrorBoundary>
    </AppLayout>
  );
}
