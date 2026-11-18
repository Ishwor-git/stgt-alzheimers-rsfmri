/** Behaviour knobs (no styling here). */
export const appConfig = {
  apiBase: import.meta.env.VITE_API_BASE ?? "/api",
  pollMs: 2000, // prediction status polling while queued/running
  retries: 2, // retries for network errors and 5xx (never 4xx)
  pageSize: 20,
  recentScans: 5, // rows in the overview's "Recent scans"
  upload: {
    accept: [".npz"],
    /** Same rule as the backend (app/common/constants/upload.py SUBJECT_LABEL_RE). */
    subjectLabelPattern: "^[A-Za-z0-9_.-]{1,64}$",
  },
  format: {
    dateTime: { dateStyle: "medium", timeStyle: "short" } satisfies Intl.DateTimeFormatOptions,
    percentDigits: 1,
    scoreDigits: 2,
    preciseDigits: 3, // significant digits for small diagnostics (completeness error)
  },
  themeStorageKey: "stgt.themeMode",
} as const;

/** Route paths; the header nav shows navItems (a subset) in this order (labels in text.nav). */
export const routes = { overview: "/", upload: "/upload", scans: "/scans", predictions: "/predictions" } as const;
/** Links to detail pages. */
export const links = {
  scans: (page: number) => (page > 0 ? `${routes.scans}?page=${page}` : routes.scans),
  scan: (scanId: number) => `${routes.scans}/${scanId}`,
  prediction: (predictionId: number) => `${routes.predictions}/${predictionId}`,
};
export const navItems = ["overview", "upload", "scans"] as const satisfies ReadonlyArray<keyof typeof routes>;
