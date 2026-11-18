import type { ReportSummary, TopConnection, TopRoi, TopWindow } from "@/api";
import { Card, type Column, Table } from "@/components";
import { text } from "@/config/text";
import { formatScore, formatSeconds, orNone } from "@/utils/format";

import styles from "./PredictionPage.module.css";

const t = text.prediction;

const roiColumns: ReadonlyArray<Column<TopRoi>> = [
  { key: "label", header: t.region, cell: (r) => r.label },
  { key: "network", header: t.network, cell: (r) => r.network },
  { key: "hemisphere", header: t.hemisphere, cell: (r) => orNone(r.hemisphere) },
  { key: "importance", header: t.importance, cell: (r) => formatScore(r.importance), align: "end" },
  { key: "direction", header: t.direction, cell: (r) => (r.direction === "supports" ? t.supports : t.opposes) },
];

const windowColumns: ReadonlyArray<Column<TopWindow>> = [
  { key: "window", header: t.window, cell: (w) => w.window + 1, align: "end" },
  {
    key: "time",
    header: t.timeRange,
    cell: (w) =>
      w.start_s == null || w.end_s == null ? text.common.none : `${formatSeconds(w.start_s)} – ${formatSeconds(w.end_s)}`,
  },
  { key: "score", header: t.score, cell: (w) => formatScore(w.score), align: "end" },
];

const connectionColumns: ReadonlyArray<Column<TopConnection>> = [
  { key: "a", header: t.roiA, cell: (c) => c.roi1 },
  { key: "b", header: t.roiB, cell: (c) => c.roi2 },
  { key: "importance", header: t.importance, cell: (c) => formatScore(c.importance), align: "end" },
];

/** Top ROIs, key windows and strongest connections from the report summary. */
export function ReportTables({ report }: { report: ReportSummary }) {
  return (
    <>
      <Card title={t.topRois}>
        <p className={styles.help}>{t.directionHelp}</p>
        <Table
          label={t.topRois}
          columns={roiColumns}
          rows={report.roi_importance.top_rois}
          rowKey={(r) => String(r.roi_index)}
        />
      </Card>
      <Card title={t.keyWindows}>
        <Table
          label={t.keyWindows}
          columns={windowColumns}
          rows={report.temporal_importance.important_time_windows}
          rowKey={(w) => String(w.window)}
        />
      </Card>
      <Card title={t.topConnections}>
        <Table
          label={t.topConnections}
          columns={connectionColumns}
          rows={report.connectivity_importance.top_connections}
          rowKey={(c) => `${c.roi1}|${c.roi2}`}
        />
      </Card>
    </>
  );
}
