/**
 * All UI copy. Guardrail (AGENTS.md): outputs are research results, never a
 * medical diagnosis, so no string here may use that wording; the only
 * exception is the disclaimer itself (enforced by tests).
 */
export const text = {
  appName: "STGT Research Dashboard",
  theme: { label: "Theme", system: "System", light: "Light", dark: "Dark" },
  status: { queued: "Queued", running: "Running", done: "Done", failed: "Failed" },
  nav: { label: "Main", overview: "Overview", upload: "Upload", scans: "Scans" },
  layout: { skipToContent: "Skip to content" },
  common: { loading: "Loading…", empty: "Nothing here yet.", retry: "Try again" },
  fileDrop: {
    prompt: "Drop a file here, or press to choose one",
    dragging: "Release to add the file",
    wrongType: "This file type is not accepted. Expected:",
  },
  errors: {
    network: "Cannot reach the backend. Is the server running?",
    unknown: "Something went wrong.",
    notFound: "Not found.",
    notReady: "Not ready yet.",
    tooLarge: "The file is too large.",
    invalid: "The request was not accepted. Check the values and try again.",
    noModel: "No trained model is loaded, so predictions are unavailable.",
  },
  /** Shown only if the backend is unreachable; must equal stgt_common DISCLAIMER. */
  disclaimerFallback:
    "Research prototype output for academic study only. This is NOT a medical " +
    "diagnosis and must not be used for clinical decision-making.",
} as const;
