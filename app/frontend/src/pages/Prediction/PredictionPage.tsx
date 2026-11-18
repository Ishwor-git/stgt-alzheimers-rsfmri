import { ApiError, type Prediction, reportUrl, usePrediction } from "@/api";
import {
  Banner,
  ButtonLink,
  Card,
  EmptyState,
  KeyValueList,
  PageHeader,
  QueryStatus,
  Spinner,
  StatusPill,
  VisuallyHidden,
} from "@/components";
import { links, routes } from "@/config/app";
import { text } from "@/config/text";
import { formatDateTime, formatId, formatPrecise, orNone } from "@/utils/format";
import { useIdParam } from "@/utils/useIdParam";

import { NotFoundPage } from "../NotFound/NotFoundPage";
import { ExplanationSection } from "./ExplanationSection";
import { ProbabilityChart } from "./ProbabilityChart";
import { ProbabilityTable } from "./ProbabilityTable";
import styles from "./PredictionPage.module.css";
import { ReportTables } from "./ReportTables";

const t = text.prediction;

function DoneContent({ prediction }: { prediction: Prediction }) {
  return (
    <>
      <div className={styles.grid}>
        <Card title={t.predictedClass}>
          <p className={styles.headline}>{orNone(prediction.predicted_class)}</p>
          {prediction.class_probabilities && (
            <ProbabilityChart
              probabilities={prediction.class_probabilities}
              predictedClass={prediction.predicted_class}
            />
          )}
          {prediction.class_probabilities && (
            <ProbabilityTable
              probabilities={prediction.class_probabilities}
              predictedClass={prediction.predicted_class}
            />
          )}
        </Card>
        <Card title={t.detailsTitle}>
          <KeyValueList
            items={[
              { key: "explained", label: t.explainedClass, value: orNone(prediction.explained_class) },
              { key: "completeness", label: t.completenessError, value: formatPrecise(prediction.completeness_error) },
              { key: "model", label: t.modelVersion, value: prediction.model_version },
              { key: "created", label: t.created, value: formatDateTime(prediction.created_at) },
              { key: "finished", label: t.finished, value: formatDateTime(prediction.finished_at) },
            ]}
          />
        </Card>
      </div>
      {prediction.report_summary && (
        <>
          <ReportTables report={prediction.report_summary} />
          <ExplanationSection predictionId={prediction.id} report={prediction.report_summary} />
        </>
      )}
    </>
  );
}

function PredictionBody({ prediction }: { prediction: Prediction }) {
  if (prediction.status === "failed") {
    return (
      <Banner tone="error" title={t.failedTitle}>
        {prediction.error ?? text.errors.unknown}
      </Banner>
    );
  }
  if (prediction.status !== "done") {
    return (
      <Card>
        <div className={styles.pending}>
          <Spinner />
          <p>{t.pending}</p>
        </div>
      </Card>
    );
  }
  return <DoneContent prediction={prediction} />;
}

function PredictionView({ predictionId }: { predictionId: number }) {
  const query = usePrediction(predictionId);
  const title = `${t.title} ${formatId(predictionId)}`;
  if (query.error instanceof ApiError && query.error.status === 404) {
    return (
      <>
        <PageHeader title={title} />
        <EmptyState
          title={t.notFound}
          action={<ButtonLink to={routes.scans}>{text.scanDetail.backToScans}</ButtonLink>}
        />
      </>
    );
  }
  const p = query.data;
  return (
    <>
      <PageHeader
        title={title}
        meta={p && <StatusPill status={p.status} />}
        actions={
          p && (
            <>
              <ButtonLink to={links.scan(p.scan_id)}>{`${text.scanFields.id} ${formatId(p.scan_id)}`}</ButtonLink>
              {p.status === "done" && (
                <ButtonLink to={reportUrl(p.id)} variant="primary" download>
                  {t.downloadPdf}
                </ButtonLink>
              )}
            </>
          )
        }
      />
      {/* Announces status changes while the page polls (queued -> running -> done). */}
      <div role="status">{p && <VisuallyHidden>{`${t.status}: ${text.status[p.status]}`}</VisuallyHidden>}</div>
      <QueryStatus query={query} errorTitle={title}>
        {(data) => <PredictionBody prediction={data} />}
      </QueryStatus>
    </>
  );
}

export function PredictionPage() {
  const predictionId = useIdParam("predictionId");
  return predictionId === null ? <NotFoundPage /> : <PredictionView key={predictionId} predictionId={predictionId} />;
}
