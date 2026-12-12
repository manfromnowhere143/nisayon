# Nisayon instrument

Home remains available while Film, Products, Laboratory, Developers and the Ricci
exhibit open through explicit navigation. Film uses the existing transport to
start and replay; at natural end, its cover and timeline reset. Products names
five directions and displays their availability: Engine is a developer preview,
Cloud and Skills are planned, Ricci Intelligence is research, and Ricci is an
unvalidated hardware concept.

The laboratory combines retained replay, bounded local contact protocols and
read-only Ricci inspection. Recorded observations, newly computed local protocol
results and authored Motion Study imagery have different meanings. A visual
robot body is not a calibrated physical measurement or a hardware connection.

The [current source record](../../docs/experiments/results/progress-2026-12-03/README.md)
reconciles the November 27 interface with December engine work. The retained
interface release passed 761 frontend tests, strict TypeScript and build, plus
desktop Chrome and phone-emulation Film checks. Physical-device acceptance
remains unperformed. Fresh checks of this source projection are recorded separately.
Source publication does not automatically deploy the website or admit a new
scientific result. The [workstream map](../../docs/STATE_OF_NISAYON.md) gives the
research and product boundaries.

## Run

```sh
cd apps/instrument
npm ci
npm run dev        # http://127.0.0.1:5173/
npm run check      # typecheck, unit tests, production build
npm run preview    # serves dist/ at http://127.0.0.1:4173/
```

Use Node 24.18.0 LTS for current development; 20.18.3 is the historical
reproduction environment. Dependencies are locked in `package-lock.json`
and stay inside this directory. React 19.3, Vite 6.4, three.js 0.186, Vitest 4.1.

`npm run build` refreshes the source inventory through `prebuild`. To build the
retained inventory without regenerating it, use `npm exec -- vite build`.
The release tooling separately qualifies exact evidence and runtime bytes before
publication. The optional local full-intro issuer reads the operator's existing
configuration outside Git; no playback signing keys belong in this checkout.

## Data

The app discovers `evidence.json`, verifies the root manifest's bytes against the
digest it names, then verifies every child file before parsing it. The default
evidence is the data lane's real D01 generation, `fixtures/ui/d01/evidence.json`
(schema `schemas/ui/generation-v1.schema.json`, generation `0ee415ad…`), served
from the repository root by a small Vite middleware in dev and preview. Another
relative path can be given with `?evidence=…`.

`public/dev-fixture/` is a **development fixture**, derived read-only from the
retained D01 diagnostic with MuJoCo 3.2.7 `mj_kinematics` on every stored `qpos`.
It is labeled as such in its manifest and in the interface, and it embeds the
separate D01 confirmation decision so the Conditions field can be exercised.
Open it with `?evidence=dev-fixture/evidence.json`. Decoders are versioned per
schema (`src/model/decodeV1.ts` for the data lane's wire schema,
`src/model/decode.ts` for the fixture); the loader selects by the `schema` field.

Regenerate it, plus the four deliberate failure variants (corrupt child bytes,
wrong root digest, missing frames, unknown schema), with the pinned environment:

```sh
PYTHONDONTWRITEBYTECODE=1 \
  /Users/danielwahnich/workspace/nisayon-codex/.venv/bin/python \
  apps/instrument/scripts/make_dev_fixture.py
```

## Selection

The URL is the selection: `g` generation, `c` case, `b` bundle, `r` run, `i` row,
`p` phase, `d` depth. An invalid or out-of-range locator opens an explicit state
and never substitutes another row. Theme, camera and panels are view state.

Keyboard: ← → step (Shift: ten rows), Home/End, Space play, M first mismatch,
P phase, R next run, V camera view, I inspector, T ground, Escape back, D diagnostics.

## Checks

`npm test` covers bounded decoding of both schemas (unknown schema, duplicate
identity, non-finite values, wrong run, row-count and frame-count mismatch,
path traversal, object paths without their digest, coordinate convention),
verified loading (changed child bytes, wrong root, missing optional frames,
unsupported schema, absent evidence, superseded load, root escape), the real
D01 generation end to end, the computed D01 first mismatch (step 0, gripper
component, reversed sign in the regression run; a clip in the reference run),
the coordinate conversion, the URL codec, and DOM-level agreement of transport,
caption and inspector in jsdom (which also exercises the SVG fallback).
Browser evidence is retained under `docs/ui/visual/` when captured.

### Interaction presentation

The shared `src/ui/focusPresentation.ts` and `src/styles/focus.css` own input
modality across routes, including styles loaded after the shell. Preserve their
cascade boundary: pointer activation and scripted heading focus must not leave
a persistent outline, while Tab, keyboard activation and forced colours retain
visible focus. Do not fix a pointer outline by calling `blur()` or disabling
focus globally. Include canvas controls through `data-focus-control`.

Use the actual click's `pointerType` before treating a zero click count as
keyboard or assistive activation. Native pointer completions can also report
zero. Genuine keyboard/assistive clicks still receive visible focus. Floating
navigation uses a small baseline cue for keyboard focus, without a surrounding
frame. Resolve focus return through every closing popover to a visible invoker.
Gate hover with both device capability and the last actual pointer type, so a
touchscreen tap on a laptop does not retain a mouse-hover appearance.

Lab progress has one owner. Use retained byte lengths and actual transfer counts
across recording and geometry loading; never reset the line at a stage change,
invent a timed percentage, or delay an already usable frame. Verification,
decoding and the first paint remain real readiness conditions.

`WorkspaceMenu`, `WorkspaceNavigation`, and `workspaceUtilities` are shared by
Lab, Library, and Ricci, including direct Ricci entry. Destinations extend down
from the cube. Appearance is the only adjacent action, on a separate 48px target
directly to its left. Tools replaces the destination list on the same vertical
axis, with a Back control and keyboard focus transfer. The list fits the visual
viewport and safe areas, including keyboard and zoom changes. Native popovers
keep Escape and light dismissal; preserve accessible names on icon-only buttons.
Ricci's dark exhibit owns its foreground independently of the saved reading
ground. Its View controls sit beside Motion Study, and its desktop transport is
centered above those controls. Evidence and Sources use the laboratory's left
reading space on desktop and a bounded reading above playback on a phone.

PWA restoration checks for an update on `pageshow`, through the same bounded
check used for visibility changes. It does not reload an active recording or
replace the selected moment. Keep update listeners removable on disposal.

Library has one selected stage and one open reading. `LibraryReading` replaces
the drawing within the same canvas; it does not create a backdrop or another
render loop. Keep stage and view controls available, restore keyboard focus on
close, and never stack readings. Long source records scroll within that bounded
reading. Public work opens the retained records without an idle rotating ticker.
The diagram is visible immediately; stage transitions remain finite and obey
reduced motion. Keep source revisions, failure states, and qualifications intact
when shortening presentation text.

A selected surface owns both its background and foreground. SVG sections use
`--svg-surface-ink`, which the global legibility policy consumes; a global theme
must not repaint selected dark text white. Check selected, hovered, focused and
disabled states with the actual lazy route stylesheet loaded. Check route entry
from both stored grounds, not only a fresh default session.

Before calling a visual interaction finished, inspect the real page with mouse,
keyboard and touch at desktop, 390 and 320 CSS px. Retain front/selected captures,
verify focus return, reduced motion, scroll and failure recovery, and distinguish
responsive emulation from physical-device testing. DOM tests cannot establish
pixel contrast, WebGL appearance or frame rate.

### Native activation and layout changes

Pointer events qualify a mesh tap or orbit; the native `click` commits the tap.
Do not open, scroll or reflow an inspector from `pointerup`: a later compatibility
click can hit a control that moved under the finger. A frame or timeout is not
an ordering guarantee. Keep cancellation and orbit ineligible for activation,
and verify that one touch produces one canvas click and zero navigation clicks.
The retained browser regression is `work/research/ricci-exhibit-2026-11-23/mesh/tap_activation_qa.mjs`.
