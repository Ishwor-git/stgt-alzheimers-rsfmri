import { useSearchParams } from "react-router-dom";

import { useScans } from "@/api";
import { Button, ButtonLink, Card, EmptyState, PageHeader, QueryStatus, Table } from "@/components";
import { appConfig, routes } from "@/config/app";
import { text } from "@/config/text";

import { scanColumns } from "../scanColumns";
import styles from "./ScansPage.module.css";

const t = text.scans;

/** Scan history, newest first; ?page=N (0-based) keeps the page in the URL. */
export function ScansPage() {
  const [params, setParams] = useSearchParams();
  const page = Math.max(0, Number.parseInt(params.get("page") ?? "0", 10) || 0);
  const scans = useScans(page);
  const goTo = (next: number) => setParams(next > 0 ? { page: String(next) } : {});

  return (
    <>
      <PageHeader
        title={t.title}
        actions={
          <ButtonLink to={routes.upload} variant="primary">
            {text.overview.uploadAction}
          </ButtonLink>
        }
      />
      <Card>
        <QueryStatus query={scans} errorTitle={t.title}>
          {(rows) => (
            <>
              {rows.length === 0 ? (
                <EmptyState
                  title={page === 0 ? text.overview.noScansTitle : t.emptyTitle}
                  description={page === 0 ? text.overview.noScansDescription : undefined}
                  action={
                    page > 0 && (
                      <Button variant="secondary" onClick={() => goTo(0)}>
                        {t.firstPage}
                      </Button>
                    )
                  }
                />
              ) : (
                <Table label={t.tableLabel} columns={scanColumns} rows={rows} rowKey={(s) => String(s.id)} />
              )}
              <nav className={styles.pager} aria-label={t.pagerLabel}>
                <Button variant="secondary" size="sm" disabled={page === 0} onClick={() => goTo(page - 1)}>
                  {text.common.previous}
                </Button>
                <span>
                  {text.common.page} {page + 1}
                </span>
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={rows.length < appConfig.pageSize}
                  onClick={() => goTo(page + 1)}
                >
                  {text.common.next}
                </Button>
              </nav>
            </>
          )}
        </QueryStatus>
      </Card>
    </>
  );
}
