---
name: factory-ui
description: Self-contained UI & UX craft standard for Web (React/Next.js/HTML/CSS) and Mobile (Expo/React Native/Android/iOS) tasks in Mandos. Defines design-system adherence, required UX state matrix, responsive/a11y floors, and bounded visual iteration.
---

Use this standard whenever a spec has `## UI / UX` or a task builds/changes screens, components, or visual layout (skip for backend-only tasks). If the user also installed and vetted the optional `impeccable` skill, apply its deeper critique/audit playbooks alongside these rules.

## 1. Design Context First
- Read `DESIGN.md` and `PRODUCT.md` (fallback: `docs/design-system.md`) plus `docs/feature-map.md` before writing UI code.
- Use the repo's semantic design tokens, typography scale, spacing grid, and existing UI primitives. Never hardcode one-off hex colors, ad-hoc font sizes, or duplicate buttons/cards when a primitive exists.
- Keep one clear primary action per screen or modal; secondary and destructive actions must be visually subordinate.

## 2. Complete State Matrix (No Happy-Path-Only UI)
Every data-driven or interactive view must explicitly handle all applicable states from `## UI / UX`:
- **Loading:** skeleton or calm inline progress with zero jarring layout shift.
- **Empty:** concise explanation plus one concrete action (no blank screen).
- **Error:** plain-language message plus a working retry/recovery path (never silent failure or raw stack trace).
- **Disabled / Busy:** prevent double-submit and show clear feedback while in flight.
- **Long text / Overflow:** long titles, emails, numbers, and localized strings wrap or truncate cleanly without clipping or pushing buttons off-screen.

## 3. Platform, Responsive & Accessibility Floors
- **Web:** clean layout at desktop (`1440x900`) and mobile (`390x844`), zero horizontal overflow (`scrollWidth <= clientWidth`), visible `:focus-visible` rings, semantic landmarks/buttons/labels, and keyboard-reachable controls.
- **Mobile (Expo / React Native / Android / iOS):** respect safe-area insets (top notch + bottom home indicator), handle soft keyboard avoidance so inputs and submit buttons stay visible, and survive rotation/font scaling.
- **Both:** body text contrast >= 4.5:1 (UI/large text >= 3:1), touch/click targets >= 44x44 px/pt, accessible role/label on icon-only controls, plus `testID` on controls named in `.tasks/<feature>.checks.md`.

## 4. Anti-Slop Guardrails
- No card-in-card nesting soup, no decorative clutter or stock AI gradients, no misaligned icon/text baselines, no placeholder copy (`Lorem`, `TODO`, fake hardcoded stats).
- Keep `docs/feature-map.md` updated for every screen added or changed.

## 5. Tests: Contracts, Not Pixels
- **Static unit tests verify security and behavioral contracts (CSP, no external URLs, no `innerHTML`/XSS, API schemas, state logic) — NEVER exact CSS rules, pixel heights/widths, flex values, DOM card ordering, or banning self-hosted local fonts.** Visual layout is verified by rendered screenshots (`web-tester` / `device-tester` + `ui-reviewer`).
- A redesign that trips an old brittle layout assertion retires or rewrites that assertion in the same task (it must be in the task's `Owns`); a security or contract test is never weakened.

## 6. Whole Visual Chain & Fit Foundation
- Before restyling, list every layer that draws the pixels the user sees (`Visual pipeline:` in `## UI / UX`): components/CSS, self-hosted fonts, server-rendered overlays or annotators (video/image), and which media endpoint each picture comes from (a full frame vs. a thumbnail vs. a crop). A redesign confined to CSS while a backend annotator or the wrong media endpoint draws the ugly part does not fix it: say so in the notes.
- If the UI foundation itself is the bottleneck (a growing vanilla-DOM monolith for a component-heavy screen, raster overlays burned in server-side where a browser vector HUD belongs), report it instead of polishing around it; the spec's design review decides.

## 7. Bounded Visual Iteration
- Build against `DESIGN.md` + `## UI / UX` -> capture evidence screenshots at ship (web: `web-tester` via `scripts/web.sh`, localhost only; mobile: `device-tester`) -> address `ui-reviewer` blocking (`Important`) defects once -> re-check fixed screens. Never enter an open-ended polish loop (capped by `max_review_rounds`).
