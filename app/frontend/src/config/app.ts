/** Behaviour knobs (no styling here). */
export const appConfig = {
  apiBase: import.meta.env.VITE_API_BASE ?? "/api",
  pollMs: 2000,
  pageSize: 20,
  themeStorageKey: "stgt.themeMode",
} as const;
