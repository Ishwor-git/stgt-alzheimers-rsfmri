import { Badge, type Column, Table } from "@/components";
import { text } from "@/config/text";
import { formatPercent } from "@/utils/format";

interface Row {
  name: string;
  probability: number;
}

/** Class probabilities in backend order, predicted class marked (text twin of the chart). */
export function ProbabilityTable({
  probabilities,
  predictedClass,
}: {
  probabilities: Record<string, number>;
  predictedClass: string | null;
}) {
  const t = text.prediction;
  const columns: ReadonlyArray<Column<Row>> = [
    {
      key: "class",
      header: t.className,
      cell: (r) => (
        <>
          {r.name} {r.name === predictedClass && <Badge tone="neutral">{t.predictedMark}</Badge>}
        </>
      ),
    },
    { key: "p", header: t.probability, cell: (r) => formatPercent(r.probability), align: "end" },
  ];
  const rows = Object.entries(probabilities).map(([name, probability]) => ({ name, probability }));
  return <Table label={t.probabilitiesLabel} columns={columns} rows={rows} rowKey={(r) => r.name} />;
}
