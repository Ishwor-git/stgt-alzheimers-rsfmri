import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";

import { Spinner } from "@/components";

import { routes } from "@/config/app";

import { NotFoundPage } from "./NotFound/NotFoundPage";
import { OverviewPage } from "./Overview/OverviewPage";
import { RootLayout } from "./RootLayout/RootLayout";
import { ScanDetailPage } from "./ScanDetail/ScanDetailPage";
import { ScansPage } from "./Scans/ScansPage";
import { UploadPage } from "./Upload/UploadPage";

// Charts (ECharts) and the 3D brain (Niivue) are only on this page: load them on demand.
const PredictionPage = lazy(() => import("./Prediction/PredictionPage").then((m) => ({ default: m.PredictionPage })));

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<RootLayout />}>
        <Route path={routes.overview} element={<OverviewPage />} />
        <Route path={routes.upload} element={<UploadPage />} />
        <Route path={routes.scans} element={<ScansPage />} />
        <Route path={`${routes.scans}/:scanId`} element={<ScanDetailPage />} />
        <Route path={`${routes.predictions}/:predictionId`} element={
            <Suspense fallback={<Spinner />}>
              <PredictionPage />
            </Suspense>
          } />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
