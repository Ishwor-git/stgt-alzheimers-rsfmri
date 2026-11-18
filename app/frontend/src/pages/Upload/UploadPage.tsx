import { type FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useHealth, useUploadScan } from "@/api";
import { Banner, Button, Card, FileDrop, Input, KeyValueList, PageHeader } from "@/components";
import { appConfig, links } from "@/config/app";
import { text } from "@/config/text";

import styles from "./UploadPage.module.css";

const t = text.upload;
const LABEL_RE = new RegExp(appConfig.upload.subjectLabelPattern);

/** Router state the scan page reads to confirm the upload and list duplicates. */
export interface UploadedState {
  uploaded: true;
  duplicateScanIds: number[];
}

export function UploadPage() {
  const navigate = useNavigate();
  const health = useHealth();
  const upload = useUploadScan();
  const [file, setFile] = useState<File | null>(null);
  const [rejected, setRejected] = useState<string | null>(null);
  const [label, setLabel] = useState("");

  const labelInvalid = label !== "" && !LABEL_RE.test(label);

  const onSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!file || labelInvalid) return;
    upload.mutate(
      { file, subjectLabel: label || undefined },
      {
        onSuccess: (scan) => {
          const state: UploadedState = { uploaded: true, duplicateScanIds: scan.duplicate_scan_ids };
          navigate(links.scan(scan.id), { state });
        },
      },
    );
  };

  return (
    <>
      <PageHeader title={t.title} />
      <Card>
        <form className={styles.form} onSubmit={onSubmit} noValidate>
          <p className={styles.intro}>{t.intro}</p>
          {health.data && (
            <KeyValueList items={[{ key: "rois", label: t.expectedRois, value: health.data.graph_settings.n_rois }]} />
          )}
          <FileDrop
            accept={appConfig.upload.accept}
            hint={appConfig.upload.accept.join(", ")}
            disabled={upload.isPending}
            onFile={(f) => {
              setFile(f);
              setRejected(null);
              upload.reset();
            }}
            onReject={(_f, reason) => {
              setFile(null);
              setRejected(reason);
            }}
          />
          {rejected && <Banner tone="error">{rejected}</Banner>}
          {file && <KeyValueList items={[{ key: "file", label: t.selected, value: file.name }]} />}
          <Input
            label={t.subjectLabel}
            hint={t.subjectHint}
            error={labelInvalid ? t.subjectInvalid : undefined}
            value={label}
            onChange={(e) => setLabel(e.target.value.trim())}
            autoComplete="off"
            spellCheck={false}
          />
          {upload.error && <Banner tone="error">{upload.error.message}</Banner>}
          <div>
            <Button type="submit" loading={upload.isPending} disabled={!file || labelInvalid}>
              {t.submit}
            </Button>
          </div>
        </form>
      </Card>
    </>
  );
}
