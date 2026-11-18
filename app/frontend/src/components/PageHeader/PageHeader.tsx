import type { ReactNode } from "react";

import styles from "./PageHeader.module.css";

interface PageHeaderProps {
  title: ReactNode;
  /** Shown next to the title, e.g. a status pill. */
  meta?: ReactNode;
  actions?: ReactNode;
}

/** The page's single h1 with optional status and actions. */
export function PageHeader({ title, meta, actions }: PageHeaderProps) {
  return (
    <div className={styles.header}>
      <div className={styles.titleRow}>
        <h1 className={styles.title}>{title}</h1>
        {meta}
      </div>
      {actions && <div className={styles.actions}>{actions}</div>}
    </div>
  );
}
