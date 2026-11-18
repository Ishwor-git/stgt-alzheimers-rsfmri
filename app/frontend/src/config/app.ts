/** Behaviour knobs (no styling here). */
export const appConfig = {
  apiBase: import.meta.env.VITE_API_BASE ?? "/api",
  pollMs: 2000,
  pageSize: 20,
  themeStorageKey: "stgt.themeMode",
} as const;

/** Route paths; the header nav shows navItems in this order (labels in text.nav). */
export const routes = { overview: "/", upload: "/upload", scans: "/scans" } as const;
export const navItems = ["overview", "upload", "scans"] as const satisfies ReadonlyArray<keyof typeof routes>;
