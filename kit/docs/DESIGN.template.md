# DESIGN.md — Project Design System & Visual Context
<!-- Copy to `DESIGN.md` (or `docs/design-system.md`) at repo root and fill in. Read by `/factory-spec`, `implementer`, and `ui-reviewer`. -->

## Product & Surface Mode
- **Product:** <1 sentence: who uses this and what they do here>
- **Primary mode:** Operate | Persuade | Read | Experience
- **Platforms & viewports:** <e.g. Web: desktop 1440x900, mobile 390x844 | Mobile: Expo Android + iOS (portrait + safe-area/keyboard)>
- **Theme:** Light only | Dark only | Light + Dark (respect system preference)

## Color Tokens (use semantic tokens, never raw one-off hex codes)
- **Surfaces:** `bg-canvas` / `bg-surface` / `bg-elevated` -> `<token names or file path>`
- **Ink / Text:** `text-primary` / `text-secondary` / `text-muted` (min contrast 4.5:1 body, 3:1 large/UI)
- **Accent & Semantic:** `accent-primary`, `danger`, `warning`, `success`

## Typography & Spacing
- **Fonts:** Display `<family>`, Body `<family>`, Mono `<family>`
- **Scale & rhythm:** <e.g. 4px/8px grid; body 15–16px / 1.5 line-height; truncate long labels with ellipsis, never clip>
- **Radii & elevation:** <e.g. cards 12px, controls 8px, subtle hairline borders over heavy shadows>

## Components & Reuse
- **Primitive library / path:** `<e.g. src/components/ui/ — Button, Input, Card, EmptyState, ErrorBanner>`
- **Icons:** `<library + standard sizes>`
- **Rule:** Reuse existing primitives; do not invent one-off buttons, modals, or spacing constants.

## Required UX States (every interactive/data view)
- `loading` (skeleton or inline spinner without layout shift)
- `empty` (clear message + single next action)
- `error` (plain-language cause + retry/recovery action)
- `disabled` / `busy` (prevent double submit; clear visual state)
- `overflow / long text` (graceful wrapping or truncation on narrow viewports)

## Anti-Patterns to Avoid Here
- Generic rainbow/purple AI gradients, card-inside-card nesting, competing primary buttons on one view
- Text overlapping or clipped on 390px web / small Android screens; inputs hidden behind the mobile keyboard
- Missing accessibility labels, invisible keyboard focus rings, or touch targets smaller than 44x44
