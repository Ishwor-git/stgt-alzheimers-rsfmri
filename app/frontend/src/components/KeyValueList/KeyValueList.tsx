import type { ReactNode } from "react";

import styles from "./KeyValueList.module.css";

export interface KeyValueItem {
  key: string;
  label: ReactNode;
  value: ReactNode;
}

/** Label/value pairs as a description list. */
export function KeyValueList({ items }: { items: readonly KeyValueItem[] }) {
  return (
    <dl className={styles.list}>
      {items.map((item) => (
        <div key={item.key} className={styles.item}>
          <dt className={styles.label}>{item.label}</dt>
          <dd className={styles.value}>{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}
