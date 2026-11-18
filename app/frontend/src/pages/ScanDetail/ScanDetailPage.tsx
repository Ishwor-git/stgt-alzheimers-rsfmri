import { Link, useLocation, useNavigate } from "react-router-dom";

import { ApiError, type Prediction, type Scan, useCreatePrediction, useHealth, useScan, useScanPredictions } from "@/api";
import {
  Banner,
  Button,
  ButtonLink,
  Card,
  type Column,
  EmptyState,
  KeyValueList,
  PageHeader,
  QueryStatus,
  StatusPill,
  Table,
} from "@/components";
import { links, routes } from "@/config/app";
import { text } from "@/config/text";
import { formatDateTime, formatId, formatSeconds, orNone } from "@/utils/format";
import { useIdParam } from "@/utils/useIdParam";

import { NotFoundPage } from "../NotFound/NotFoundPage";
import type { UploadedState } from "../Upload/UploadPage";

const t = text.scanDetail;
const f = text.scanFields;

const predictionColumns: ReadonlyArray<Column<Prediction>> = [
  { key: "id", header: text.prediction.id, cell: (p) => <Link to={links.prediction(p.id)}>{formatId(p.id)}</Link> },
  { key: "status", header: text.prediction.status, cell: (p) => <StatusPill status={p.status} /> },
  { key: "class", header: text.prediction.predictedClass, cell: (p) => orNone(p.predicted_class) },
  { key: "model", header: text.prediction.modelVersion, cell: (p) => p.model_version },
  { key: "created", header: text.prediction.created, cell: (p) => formatDateTime(p.created_at) },
  { key: "finished", header: text.prediction.finished, cell: (p) => formatDateTime(p.finished_at) },
];

function ScanFields({ scan }: { scan: Scan }) {
  return (
    <KeyValueList
      items={[
        { key: "label", label: f.subjectLabel, value: orNone(scan.subject_label) },
        { key: "rois", label: f.rois, value: scan.n_rois },
        { key: "volumes", label: f.volumes, value: scan.n_volumes },
        { key: "tr", label: f.tr, value: formatSeconds(scan.tr) },
        { key: "duration", label: f.duration, value: formatSeconds(scan.duration_s) },
        { key: "uploaded", label: f.uploaded, value: formatDateTime(scan.uploaded_at) },
      ]}
    />
  );
}

function UploadNotice({ state }: { state: UploadedState }) {
  return (
    <Banner tone="info" title={text.upload.uploaded}>
      {state.duplicateScanIds.length > 0 && (
        <p>
          {text.upload.duplicates}{" "}
          {state.duplicateScanIds.map((id, i) => (
            <span key={id}>
              {i > 0 && ", "}
              <Link to={links.scan(id)}>{formatId(id)}</Link>
            </span>
          ))}
        </p>
      )}
    </Banner>
  );
}

function ScanDetail({ scanId }: { scanId: number }) {
  const navigate = useNavigate();
  const location = useLocation();
  const uploaded = (location.state as UploadedState | null)?.uploaded ? (location.state as UploadedState) : null;
  const scan = useScan(scanId);
  const predictions = useScanPredictions(scanId);
  const health = useHealth();
  const create = useCreatePrediction(scanId);
  const modelLoaded = health.data?.model_loaded === true;

  if (scan.error instanceof ApiError && scan.error.status === 404) {
    return (
      <>
        <PageHeader title={`${f.id} ${formatId(scanId)}`} />
        <EmptyState title={t.notFound} action={<ButtonLink to={routes.scans}>{t.backToScans}</ButtonLink>} />
      </>
    );
  }

  const run = (
    <Button
      loading={create.isPending}
      disabled={!modelLoaded}
      onClick={() => create.mutate(undefined, { onSuccess: (p) => navigate(links.prediction(p.id)) })}
    >
      {t.run}
    </Button>
  );

  return (
    <>
      <PageHeader title={`${f.id} ${formatId(scanId)}`} actions={run} />
      {uploaded && <UploadNotice state={uploaded} />}
      {health.data && !modelLoaded && <Banner tone="info">{text.errors.noModel}</Banner>}
      {create.error && <Banner tone="error">{create.error.message}</Banner>}
      <Card>
        <QueryStatus query={scan}>{(data) => <ScanFields scan={data} />}</QueryStatus>
      </Card>
      <Card title={t.predictionsTitle}>
        <QueryStatus query={predictions} errorTitle={t.predictionsTitle}>
          {(rows) => (
            <Table
              label={t.tableLabel}
              columns={predictionColumns}
              rows={rows}
              rowKey={(p) => String(p.id)}
              empty={t.noPredictions}
            />
          )}
        </QueryStatus>
      </Card>
    </>
  );
}

export function ScanDetailPage() {
  const scanId = useIdParam("scanId");
  return scanId === null ? <NotFoundPage /> : <ScanDetail key={scanId} scanId={scanId} />;
}
