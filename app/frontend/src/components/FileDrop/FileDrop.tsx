import { type DragEvent, type KeyboardEvent, type ReactNode, useId, useRef, useState } from "react";

import { text } from "@/config/text";

import { cx } from "../cx";
import styles from "./FileDrop.module.css";

interface FileDropProps {
  /** Accepted file extensions, e.g. [".npz"]. */
  accept: readonly string[];
  onFile: (file: File) => void;
  onReject?: (file: File, reason: string) => void;
  hint?: ReactNode;
  disabled?: boolean;
}

/** Drag-and-drop or click/keyboard file picker; checks the extension client-side. */
export function FileDrop({ accept, onFile, onReject, hint, disabled = false }: FileDropProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const baseId = useId();
  const promptId = `${baseId}-prompt`;
  const hintId = `${baseId}-hint`;

  const take = (file: File | undefined) => {
    if (!file || disabled) return;
    const name = file.name.toLowerCase();
    if (accept.some((ext) => name.endsWith(ext.toLowerCase()))) onFile(file);
    else onReject?.(file, `${text.fileDrop.wrongType} ${accept.join(", ")}`);
  };
  const open = () => {
    if (!disabled) inputRef.current?.click();
  };
  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      open();
    }
  };
  const onDragOver = (event: DragEvent) => {
    event.preventDefault();
    if (!disabled) setDragging(true);
  };
  const onDrop = (event: DragEvent) => {
    event.preventDefault();
    setDragging(false);
    take(event.dataTransfer.files[0]);
  };

  return (
    <div>
      <div
        role="button"
        tabIndex={disabled ? -1 : 0}
        aria-disabled={disabled || undefined}
        aria-labelledby={promptId}
        aria-describedby={hint ? hintId : undefined}
        className={cx(styles.drop, dragging && styles.dragging, disabled && styles.disabled)}
        onClick={open}
        onKeyDown={onKeyDown}
        onDragOver={onDragOver}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
      >
        <span id={promptId}>{dragging ? text.fileDrop.dragging : text.fileDrop.prompt}</span>
        {hint && (
          <span id={hintId} className={styles.hint}>
            {hint}
          </span>
        )}
      </div>
      {/* Outside the drop zone so its click does not bubble back into open(). */}
      <input
        ref={inputRef}
        type="file"
        hidden
        tabIndex={-1}
        accept={accept.join(",")}
        onChange={(event) => {
          take(event.target.files?.[0]);
          event.target.value = "";
        }}
      />
    </div>
  );
}
