import type { KeyboardEvent, ReactNode } from "react";

import { text } from "@/config/text";

import { cx } from "../cx";
import styles from "./Table.module.css";

export interface Column<T> {
  key: string;
  header: ReactNode;
  cell: (row: T) => ReactNode;
  align?: "start" | "end";
}

interface TableProps<T> {
  columns: ReadonlyArray<Column<T>>;
  rows: readonly T[];
  rowKey: (row: T) => string;
  /** Accessible name of the table. */
  label: string;
  empty?: ReactNode;
  /** Makes rows clickable (mouse and Enter key). */
  onRowClick?: (row: T) => void;
}

export function Table<T>({ columns, rows, rowKey, label, empty = text.common.empty, onRowClick }: TableProps<T>) {
  const onKey = (row: T) => (event: KeyboardEvent) => {
    if (event.key === "Enter") onRowClick?.(row);
  };
  return (
    // The wrapper scrolls sideways on narrow screens; focusable so keyboard users can scroll it.
    <div className={styles.wrap} role="region" aria-label={label} tabIndex={0}>
      <table className={styles.table} aria-label={label}>
        <thead>
          <tr>
            {columns.map((col) => (
              <th key={col.key} scope="col" className={cx(styles.th, col.align === "end" && styles.end)}>
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td className={cx(styles.td, styles.empty)} colSpan={columns.length}>
                {empty}
              </td>
            </tr>
          ) : (
            rows.map((row) => (
              <tr
                key={rowKey(row)}
                className={cx(styles.row, onRowClick && styles.clickable)}
                tabIndex={onRowClick ? 0 : undefined}
                onClick={onRowClick ? () => onRowClick(row) : undefined}
                onKeyDown={onRowClick ? onKey(row) : undefined}
              >
                {columns.map((col) => (
                  <td key={col.key} className={cx(styles.td, col.align === "end" && styles.end)}>
                    {col.cell(row)}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
