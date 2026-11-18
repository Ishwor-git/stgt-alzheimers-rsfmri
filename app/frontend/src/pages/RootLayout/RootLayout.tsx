import { Outlet } from "react-router-dom";

import { useHealth } from "@/api";
import { AppLayout } from "@/components";
import { ModelStatus } from "@/features/modelStatus/ModelStatus";

/** App frame for every route: header with model status, the backend's disclaimer. */
export function RootLayout() {
  const health = useHealth();
  return (
    <AppLayout status={<ModelStatus />} disclaimer={health.data?.disclaimer}>
      <Outlet />
    </AppLayout>
  );
}
