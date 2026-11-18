import { type ReactNode, useEffect } from "react";

import { text } from "@/config/text";

import styles from "./PageHeader.module.css";

interface PageHeaderProps {
  title: string;
  /** Shown next to the title, e.g. a status pill. */
  meta?: ReactNode;
  actions?: ReactNode;
}

/** The page's single h1 with optional status and actions; also sets the browser tab title. */
export function PageHeader({ title, meta, actions }: PageHeaderProps) {
  useEffect(() => {
    document.title = `${title}${text.layout.titleSeparator}${text.appName}`;
  }, [title]);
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
