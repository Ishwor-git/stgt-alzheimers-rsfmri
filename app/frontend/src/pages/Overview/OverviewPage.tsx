import { type Health, useHealth, useScans } from "@/api";
import { ButtonLink, Card, EmptyState, KeyValueList, PageHeader, QueryStatus, Table } from "@/components";
import { appConfig, routes } from "@/config/app";
import { text } from "@/config/text";
import { formatSeconds, orNone } from "@/utils/format";

import { scanColumns } from "../scanColumns";
import styles from "./OverviewPage.module.css";

const t = text.overview;

function ModelCard({ health }: { health: Health }) {
  const g = health.graph_settings;
  return (
    <Card title={t.modelTitle}>
      <p>{health.model_loaded ? t.modelReady : text.errors.noModel}</p>
      <KeyValueList
        items={[
          { key: "version", label: t.modelVersion, value: orNone(health.model_version) },
          { key: "rois", label: t.nRois, value: g.n_rois },
          { key: "window", label: t.window, value: formatSeconds(g.window_seconds) },
          { key: "stride", label: t.stride, value: formatSeconds(g.stride_seconds) },
          { key: "tr", label: t.targetTr, value: formatSeconds(g.target_tr) },
          { key: "topk", label: t.topK, value: g.top_k_edges },
        ]}
      />
    </Card>
  );
}

export function OverviewPage() {
  const health = useHealth();
  const scans = useScans(0);
  const upload = (
    <ButtonLink to={routes.upload} variant="primary">
      {t.uploadAction}
    </ButtonLink>
  );
  return (
    <>
      <PageHeader title={t.title} actions={upload} />
      <div className={styles.grid}>
        <QueryStatus query={health} errorTitle={t.modelTitle}>
          {(data) => <ModelCard health={data} />}
        </QueryStatus>
        <Card
          title={t.recentTitle}
          actions={
            <ButtonLink to={routes.scans} size="sm">
              {t.viewAll}
            </ButtonLink>
          }
        >
          <QueryStatus query={scans} errorTitle={t.recentTitle}>
            {(rows) =>
              rows.length === 0 ? (
                <EmptyState title={t.noScansTitle} description={t.noScansDescription} action={upload} />
              ) : (
                <Table
                  label={t.recentTitle}
                  columns={scanColumns}
                  rows={rows.slice(0, appConfig.recentScans)}
                  rowKey={(s) => String(s.id)}
                />
              )
            }
          </QueryStatus>
        </Card>
      </div>
    </>
  );
}
