import { Route, Routes } from "react-router-dom";

import { routes } from "@/config/app";

import { NotFoundPage } from "./NotFound/NotFoundPage";
import { OverviewPage } from "./Overview/OverviewPage";
import { PredictionPage } from "./Prediction/PredictionPage";
import { RootLayout } from "./RootLayout/RootLayout";
import { ScanDetailPage } from "./ScanDetail/ScanDetailPage";
import { ScansPage } from "./Scans/ScansPage";
import { UploadPage } from "./Upload/UploadPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<RootLayout />}>
        <Route path={routes.overview} element={<OverviewPage />} />
        <Route path={routes.upload} element={<UploadPage />} />
        <Route path={routes.scans} element={<ScansPage />} />
        <Route path={`${routes.scans}/:scanId`} element={<ScanDetailPage />} />
        <Route path={`${routes.predictions}/:predictionId`} element={<PredictionPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
