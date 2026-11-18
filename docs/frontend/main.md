# Frontend (research dashboard)

React + TypeScript single-page app in `app/frontend/` for the STGT backend:
upload a preprocessed scan, run a prediction, and inspect the GB-IG explanation
(charts, 3D brain, PDF report). **Research prototype only: nothing it shows is
a medical diagnosis.** The backend's disclaimer is shown on every page.

## Run it

```bash
# terminal 1, repo root
uvicorn app.backend.main:app --reload          # API on :8000
# terminal 2
cd app/frontend
npm install                                    # once
npm run dev                                    # http://localhost:5173 (proxies /api -> :8000)
```

| Script | What it does |
|---|---|
| `npm run dev` | Vite dev server with the `/api` proxy |
| `npm run build` | type-check, then production build into `dist/` |
| `npm run typecheck` | `tsc --noEmit` |
| `npm run lint` | ESLint (app + tests) and Stylelint (CSS) |
| `npm test` | Vitest; tests live in `tests/app/frontend/` |
| `npm run gen:api` | re-export the backend OpenAPI schema and regenerate `src/api/schema.d.ts` (set `PYTHON=` to the stgt env's python if needed) |

`VITE_API_BASE` overrides the API base URL (default `/api`).

## Layout

```
app/frontend/
  public/brain/         MNI152 template for the 3D view (+ README with source, sha256, licence)
  src/config/           EVERYTHING you might want to change: colours, tokens, component designs, text
  src/theme/            turns config into CSS variables; light/dark; viewport size
  src/components/       UI kit (Button, Card, Table, ...), one folder per component
  src/api/              typed client, generated OpenAPI types, React Query hooks
  src/features/         brain view (Niivue), charts (ECharts), atlas networks, model status
  src/pages/            one folder per route
  src/utils/            formatting helpers
tests/app/frontend/src/ mirrors src/
```

| Route | Page |
|---|---|
| `/` | Overview: model status, graph settings, recent scans |
| `/upload` | Upload a `.npz` with an optional pseudonymous subject label |
| `/scans` | Scan history, paginated (`?page=N`) |
| `/scans/:id` | Scan details, its predictions, "Run prediction" |
| `/predictions/:id` | Status (polled), probabilities, report tables, 3D brain, importance over time, region × time heatmap, PDF download. Loaded on demand (ECharts and Niivue stay out of the main bundle) |

## How the design system works

Everything visual is **data in `src/config/`**; component code contains no
colours, sizes or fonts.

```
palette.ts  ──derive.ts (OKLCH shade scales)──▶  colour roles per theme (tokens.ts)
tokens.ts   (space, radius, font, duration, layout, breakpoints)
components.ts  (each component's look as NAMES of roles/tokens)
        │
        ▼  theme/cssVariables.ts
CSS variables on <html>:  --color-primary, --space-md, --button-primary-bg, ...
        │
        ▼
component CSS modules read only var(--...)
```

Guards that keep it that way (they fail `npm run lint` / `npm test`):
- ESLint: no colour literals in TS outside `palette.ts`.
- Stylelint: no hex, named colours, colour functions or px/rem/em/pt units in CSS.
- Contrast test: every text/background pair in `tokens.ts` `contrastPairs` meets
  its WCAG ratio in **both** themes.
- Config-usage test: every key in `components.ts` is used by some CSS.
- Wording test: no UI text says "diagnosis" except the disclaimer.

## Recipes

### Change a colour

Edit one entry in `src/config/palette.ts`, e.g. `primary: "#2F5D8C"`. Both
themes, all buttons, links, focus rings, charts and the brain view follow.
Run `npm test`: if the new colour is too light/dark for readable text, the
contrast test names the failing pair. Fix it by choosing another value or by
moving the role to another shade in `tokens.ts` (`intentShades` / `baseRoles`).

- Which shade a role uses (per theme): `tokens.ts` → `baseRoles`, `intentShades`.
- Importance colour ramp (heatmap, brain nodes): `palette.importance`.
- Network colours (brain, heatmap labels): `palette.networks`.

### Change a button design

`src/config/components.ts` → `button`. Values are names of roles/tokens:

```ts
button: {
  radius: "md",            // tokens.ts radius
  sizes: { md: { padY: "sm", padX: "lg", fontSize: "sm", gap: "sm" } },
  variants: {
    primary: { bg: "primary", bgHover: "primaryHover", text: "onPrimary", border: "primary", ... },
  },
}
```

- Rounder buttons: `radius: "pill"`.
- **New variant:** add e.g. `outline: { bg: "transparent", ... }` under `variants`.
  The type `ButtonVariant` picks it up, so `<Button variant="outline">` works
  with **no CSS change**: the component points its `--slot-*` variables at the
  new config entry.
- Same for `sizes`, and for `tones` of `badge` / `banner`. A tone is a single
  intent name (`"success"`); its background, text and border are derived.

Other components (card, table, input, nav, segmented control, brain view,
charts, ...) work the same way: change the names in their entry. A key that
is a new kind of value (not seen before) must be added to `KEY_KIND` in
`src/theme/cssVariables.ts`, which says which token family it refers to.

### Change spacing, fonts, sizes

`src/config/tokens.ts`: `space`, `radius`, `fontSize`, `fontWeight`, `font`
(families), `duration`, `layout` (max width, chart and brain heights) and
`breakpoints` (px; CSS uses `:root[data-viewport="xs"]` etc., set by
`ViewportProvider`, because media queries cannot read variables).

### Change text

All copy is in `src/config/text.ts` (labels, headings, help, error messages
per HTTP status). Keep the guardrail wording: say "predicted class", never
"diagnosis".

### Change behaviour

`src/config/app.ts`: API base, polling interval, page size, upload accept list
and subject-label rule (must equal the backend's `SUBJECT_LABEL_RE`; a test
checks it), number formats, routes.

### Charts and the brain view

- `src/config/charts.ts`: chart text, axis, tooltip and series colours as
  role names; resolved per theme, so charts follow light/dark.
- `src/config/brain.ts`: template file, template opacity, background role,
  node size range (mm), initial colouring, edge width, camera angle. To use
  another template, put it in `public/brain/` (with its licence) and change
  `templateUrl`.

### Add a component

1. Add its design to `components.ts` (names of roles/tokens only).
2. `src/components/<Name>/<Name>.tsx` + `<Name>.module.css` reading
   `var(--<name>-<key>)`; export it from `src/components/index.ts`.
3. A test in `tests/app/frontend/src/components/`.

## API layer

- `src/api/openapi.json` and `schema.d.ts` are generated (`npm run gen:api`);
  a backend test fails if the committed `openapi.json` is out of date.
- `types.ts` gives readable names to the generated types.
- `client.ts` maps HTTP errors to `ApiError` with a message from `text.errors`
  (the backend's detail is shown for 409/413/422).
- One hook per endpoint in `api/hooks/`. Predictions are polled every
  `appConfig.pollMs` until done/failed. 4xx responses are never retried.

## Accessibility and responsiveness

- Skip link; after navigation, focus moves to `<main>`; each page sets the
  browser tab title.
- Focus ring from tokens on every control; tables scroll sideways on phones
  and are keyboard-focusable.
- Errors use `role="alert"`; prediction status changes are announced
  (`role="status"`).
- Charts and the 3D canvas have text labels (`role="img"`), and the same data
  is available as tables.
- "Reduce motion" turns off transitions and slows the spinner.
- At phone width (viewport `xs`) the nav gets its own row, page padding
  shrinks and the brain view is shorter (`layout.brainCompact`).
- A part of a page that fails to render (or a lazily loaded chunk that fails
  to download) shows an error banner with a retry instead of a blank page;
  the 3D view has its own boundary, so the rest of the prediction page stays.

## Known limits

- The 3D view needs WebGL 2; without it a notice is shown (tables remain).
- Production build warns about chunks over 500 kB: these are the lazily
  loaded Niivue/ECharts chunks only (main bundle ~340 kB).
- The scans table has no "latest prediction" column: the backend does not
  return it per scan.
- Phase 2 (raw DICOM upload with preprocessing) is not implemented.
