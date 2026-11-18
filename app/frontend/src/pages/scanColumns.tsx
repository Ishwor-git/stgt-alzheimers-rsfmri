/** Scan table columns shared by Overview (recent) and Scans (history). */
import { Link } from "react-router-dom";

import type { Scan } from "@/api";
import type { Column } from "@/components";
import { links } from "@/config/app";
import { text } from "@/config/text";
import { formatDateTime, formatId, formatSeconds, orNone } from "@/utils/format";

export const scanColumns: ReadonlyArray<Column<Scan>> = [
  {
    key: "id",
    header: text.scanFields.id,
    cell: (s) => <Link to={links.scan(s.id)}>{formatId(s.id)}</Link>,
  },
  { key: "label", header: text.scanFields.subjectLabel, cell: (s) => orNone(s.subject_label) },
  { key: "volumes", header: text.scanFields.volumes, cell: (s) => s.n_volumes, align: "end" },
  { key: "tr", header: text.scanFields.tr, cell: (s) => formatSeconds(s.tr), align: "end" },
  { key: "duration", header: text.scanFields.duration, cell: (s) => formatSeconds(s.duration_s), align: "end" },
  { key: "uploaded", header: text.scanFields.uploaded, cell: (s) => formatDateTime(s.uploaded_at) },
];
