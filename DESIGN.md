---
# gstack: design-md-format=spec
name: LegWork
description: Observatory. A cinematic tunnel of every raise as the way in, then a calm, exact research desk in blue-black ink with one cobalt accent.
colors:
  ink: "#070A1F"
  surface: "#0E1233"
  surface-2: "#151A45"
  border: "#262C5C"
  text: "#EEF0FF"
  text-muted: "#9AA1C9"
  accent: "#8EA0FF"
  core: "#2B4BFF"
  label: "#E9ECFF"
  on-label: "#0B0F2E"
  red: "#FF8A8A"
  green: "#5EE6A0"
  grey: "#A3A9C2"
  red-on-label: "#B3262D"
  green-on-label: "#1F7A4B"
  grey-on-label: "#5A6080"
  bar-empty: "#1E2452"
typography:
  display:
    fontFamily: Instrument Serif
    fontWeight: 400
    fontSize: clamp(2.5rem, 6vw, 4.5rem)
    letterSpacing: -0.01em
  body:
    fontFamily: Instrument Sans
    fontSize: 1rem
    lineHeight: 1.5
  label:
    fontFamily: Instrument Sans
    fontSize: 0.75rem
    letterSpacing: 0.04em
  mono:
    fontFamily: JetBrains Mono
    fontFeature: tnum
rounded:
  sm: 4px
  md: 8px
  lg: 12px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 32px
  2xl: 48px
components:
  link:
    textColor: "{colors.accent}"
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
  tunnel-tile:
    backgroundColor: "{colors.label}"
    textColor: "{colors.on-label}"
    rounded: "{rounded.sm}"
---

# LegWork

## Overview

**Creative North Star:** Observatory. The tunnel is the telescope: you fly past every raise we track. The pages are the logbook: dense, sourced, calm.
**Product context:** research site for Solana startup token raises (MetaDAO, Star) for investors deciding whether to back a raise. Evidence, not advice. Data-heavy web app.
**Memorable thing:** "There's a whole world of raises here." Every decision serves scale you can fly into.
**Mode per surface:**
- Experience: the Discover opener (tunnel).
- Operate: Discover table, Compare, Coverage, Check my bag.
- Read: project pages, Methodology, About.
**Reference:** owner's screen-recording of a zoetrope tunnel site (effect only; no copy or branding taken).
**Key characteristics:**
- A ring-lined tunnel spinning around a cobalt core, blurring as you move.
- Blue-black ink everywhere, never neutral grey-black.
- One accent colour: cobalt. Red, green and grey belong to flags only.
- Tunnel tiles show each project's own site; everywhere else projects appear as type, with no avatars or score badges.

## Colors

**Strategy:** Committed. Cobalt owns the page. `core` (#2B4BFF) is the tunnel core and tile tickers; `accent` (#8EA0FF) is the text-safe tint of it for links, focus rings and the one primary button. Neutrals are blue-tinted ink, derived from the core.
**Light or dark:** dark only. The use scene is evening scrolling on a laptop or phone, arriving from X or Telegram, and the tunnel needs a dark ground. The previous follow-the-OS light theme is retired.
Flag colours are reserved: red, green and grey notes never appear as decoration and never as the accent. Tiles in the tunnel are pale `label` cards, so flags on them use the darker `*-on-label` variants.

## Typography

- **Instrument Serif** (Google Fonts, OFL, 400 only): display voice. Opener caption, page titles (h1), tunnel tile names. Never below 1.5rem: it is too light there; section headings stay in Instrument Sans semibold. Always upright; never italic for emphasis.
- **Instrument Sans** (Google Fonts, OFL, variable): body and UI. Allowed on an Operate surface; it pairs with the serif by design.
- **JetBrains Mono** (Google Fonts, OFL, variable): tickers, wallet and mint addresses, the tunnel's numbers and depth line. Table figures stay in Instrument Sans with tabular figures (`.tabular`), because table cells mix numbers with words like "Unknown".
Loaded with `next/font/google` (self-hosted at build, `display: swap`). Scale: display clamp(2.5rem, 6vw, 4.5rem), h1 2rem, h2 1.25rem, body 1rem, small 0.875rem, label 0.75rem. Never past 6rem.

## Layout

Opener: full-bleed poster, caption bottom-left, as in the reference. Inside: max width 72rem (6xl), 12-column grid, tables are the main content. Structure is a ledger: hairline rules (`.panel`), serif page and section titles (`.page-title`, `.section-title`), no filled card boxes. Spacing on a 4px base: tight in tables (8px cell padding), generous in the opener.

## Elevation & Depth

Depth comes from the tunnel's real 3D and from surface steps (ink → surface → surface-2), not from shadows or glows. The cobalt core is the only lit object and the only glow in the system.

## Shapes

Radii: 4px tiles, inputs and buttons; 8px popovers; 12px panels. A tunnel tile has one notched corner that says its launchpad: MetaDAO top-left, Star top-right. The notch is the signal; colour is not used for launchpad.

## Components

- **Tunnel tile ("label")**: huge mono ticker in cobalt, project name in the serif, launchpad and category in small sans, and a flag tally strip along the bottom (✕ n red · ✓ n green · ? n unknown), matching the Flags column in tables. Hover pauses the ring. Click opens the project page.
- **Flags**: icon + word + colour, always all three.
- **Coverage bars**: filled = evidence found; unchecked = dashed outline with "? Unknown". Never an empty bar that reads as zero.
- **Source**: every fact carries its source link and checked time.
- Focus: 2px `accent` outline, 2px offset, on every interactive element.

## Do's and Don'ts

- Do show denominators on every aggregate ("23 of 40").
- Do order the tunnel by raise date: newest at the mouth, older the deeper you go.
- Do pair every colour signal with an icon and a word.
- Don't use cobalt for anything that reads as a verdict.
- Don't add avatars, star ratings or score badges. Site screenshots appear only on tunnel tiles.
- Don't add purple or blue-to-purple gradients, glows on cards, or frosted glass.
- Don't repeat projects in the tunnel to pad it; it grows with the data.

## Motion

- **Approach:** expressive in the opener; minimal-functional elsewhere.
- **Easing:** ease-out `cubic-bezier(0.16, 1, 0.3, 1)` to enter and exit, ease-in-out `cubic-bezier(0.65, 0, 0.35, 1)` to move, `linear` for the ring spin.
- **Duration:** hover and press 100-150ms; controls 150-250ms.
- **The one authored moment:** the fly-in. Scroll moves the camera through the rings while a live depth line reads the raise date and "n of total" you have passed; at the core the camera slides and turns so the core sits right and the page index opens on the left. Smoothness beats blur: scrolling only changes transform and opacity on four elements, and no tile carries a filter.
- **Reduced motion:** rings stop spinning; scroll still moves the camera because the user drives it.

## Decisions Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-12-03 | Initial design system created | /design-consultation from the owner's tunnel reference and the product rules in CLAUDE.md; ideas adopted from an independent "Specimen Descent" proposal: depth is time, mono ticker streaks, notched launchpad corner, shared tally strip |
| 2026-12-03 | Dark only, light theme retired | Evening use scene and the tunnel need a dark ground |
| 2026-12-03 | Tunnel tiles show screenshots of each project's own site | Owner asked for the projects' real look; dead or personal pages fall back to the type-only tile |
| 2026-12-03 | Tunnel ends by turning the camera to reveal a page index on the left | Owner request: the end of the scroll opens onto the rest of the site |
| 2026-12-03 | No aurora sky | The purple streaks in the reference were the room around the monitor, not the site |
