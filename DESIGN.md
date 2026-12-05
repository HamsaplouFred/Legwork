---
# gstack: design-md-format=spec
name: UpNComing
description: Warm black and gold. The tunnel drills from today to the oldest raise; every page below it reads as a core sample, time running downward, every fact a dated layer.
colors:
  ink: "#0C0A08"
  surface: "#181512"
  surface-2: "#221E19"
  border: "#2F2A24"
  text: "#F2EEE7"
  text-muted: "#A39D94"
  accent: "#C9A45A"
  core: "#C9A45A"
  label: "#F2EEE7"
  on-label: "#0C0A08"
  red: "#FF8F7D"
  green: "#86D6A0"
  grey: "#AAA49B"
  red-on-label: "#B3262D"
  green-on-label: "#1F7A4B"
  grey-on-label: "#5C5650"
  bar-empty: "#2A251F"
typography:
  display:
    fontFamily: Archivo
    fontWeight: 300
    fontStretch: 125%
    fontSize: clamp(2.75rem, 1.2rem + 6.4vw, 7.5rem)
    letterSpacing: -0.035em
  body:
    fontFamily: Chivo
    fontSize: 1rem
    lineHeight: 1.5
  label:
    fontFamily: Chivo
    fontSize: 0.75rem
    letterSpacing: 0.04em
  mono:
    fontFamily: Chivo Mono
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

# UpNComing

## Concept Card

```
Idea:        The tunnel drills from today down to the oldest raise. Every page under it is a core sample: time runs downward and every fact is a dated layer with its source.
Metaphor:    a borehole log (drill core, strata, depth readings), because the tunnel already says "depth is time"
Signature:   the tunnel dive on the home page (unchanged). Below it, every page opens with a bore head: a wide display title and a depth reading strip
Emotion:     first 3 seconds: falling into the raises. After that: a calm, exact log you can trust
Motion verb: settle like sediment. Things drop a short way and come to rest; rules draw left to right like a layer being laid
Screenshot:  the tunnel ring around the gold core; inside, a bore head with "40 raises · Nov 2026 to Jan 2025 · checked 2h ago" under a wide light title
```

Concepts weighed (originality / fit / feasibility / portability, lower portability is better):
- **Core sample (picked):** 4 / 5 / 5 / 2. Anchor: the tunnel already orders raises by date as depth, so the log extends a rule the site has instead of adding a new one.
- Assay office (every fact a hallmark stamped with who tested it and when): 4 / 4 / 4 / 2. Dropped because assaying reads as grading quality, which the product must never do. Its stamp idea survives in the source mark.
- One running clock (every page a single timeline): 3 / 4 / 4 / 3. Too close to a generic changelog.

Genericness check: a generic redesign would land on SaaS cards with a gold accent. Changed: no filled cards anywhere, wide light display type instead of a bold sans, every page head carries real readings (counts, date range, last checked) instead of an eyebrow label, and hovers move like a layer settling rather than glowing.

## Product rules (never change with the look)

Unknown is never 0 and never passing. Three flag colours, notes never counted. Every fact shows its source and when it was checked; claims labelled apart from checks. Evidence, not advice. Every aggregate shows its denominator. Colour is never the only signal. Default sort is raise date, newest first.

## Colors

Tokens live in `web/app/globals.css`. **Lab paper:** you dive through the black tunnel and surface into bright pages. The tunnel, the project page's band and the footer keep the night through a scoped `.dark` / `.tunnel` token set.
- Paper: `ground` #E6E3DC pale stone (cool, not cream), `surface` #DCD8D0, `surface-2` #D0CBC1
- `ink` #15130F; `muted` #5B554C (AA on ground); `line` #C4BEB3; `line-strong` #8F887C; header rule is full ink
- `accent` #7A5810 dark ochre: links, the current-page dot, the one primary fill, focus rings. Passes AA as text. Never a verdict.
- Night (scoped): the original warm black #0C0A08, off-white #F2EEE7, gold #C9A45A
- Flags on paper use the deep variants: red #A8232A, green #18683F, grey #5C5650, always with an icon and a word.

## Typography

- **Archivo** (Google, variable width 62 to 125): display only. Page titles at width 125, weight 300, tracking -0.035em, leading 0.92; section titles at width 112, weight 400. Size clamp(2.75rem, 1.2rem + 6.4vw, 7.5rem) for page titles, clamp(1.6rem, 1rem + 1.6vw, 2.4rem) for sections.
- **Archivo** at normal width is also the body and UI face: 17px, leading 1.6. Tables 15px.
- **Chivo Mono**: depth readings, dates in logs, tickers, addresses. Tabular figures.
The tunnel keeps its own Chivo captions (scoped on `.tunnel`).

## Layout

- 12-column grid, max 80rem, outer margin clamp(1.25rem, 4vw, 3.5rem).
- **Bore head** (every inner page): title on columns 1 to 9, the reading on the right as mono `dl` lines, then a full-width depth rule (ticks every 8px, a gold cursor) carrying the one-line lede.
- **Stratum** (`.ledger-row`, `.stratum`): a strong rule on top, name and mono reading in columns 1 to 3, content from column 4. Section padding varies: tight for logs, airy for project sections.
- **Discover is a showcase:** one pinned section per raise. Left: count and date, the name in wide display type, the project's own one-line description quoted as a claim with its source and read date, three facts, "See the evidence". Right: a browser frame holding a 2x capture of their site; while the section is pinned, the site scrolls inside the frame (CSS scroll-driven animation on the section's view timeline). Phones: no pinning, frame first, the site still scrolls as it passes. Captures come from `web/scripts/capture-sites.mjs` into `public/shots/` (`sites.json` holds the description, URL and capture time).
- **Project page:** the name runs full width, then a full-bleed night band holds the site screenshot beside the four facts.
- No filled cards. Lists are rows on rules. Empty states are filled on purpose (Compare shows the three newest raises; 404 shows the three newest screens).
- Phone: one column, the reading drops under the title, nav is a 3-column grid so all five places stay visible.

## Shapes

4px radius on inputs and tiles, 999px on buttons and toggles, nothing else rounded.

## Motion

- **Tunnel (unchanged):** scroll moves the camera through the rings; a live depth line reads the raise date and "n of total"; near the core the camera lands behind a small figure on a pool of gold light, and the page dock rises from the void. Hover a screen and it comes toward you. Rings stop spinning under reduced motion.
- **Everywhere else, settle:** pages enter by dropping 12px into place (520ms, ease-out `cubic-bezier(0.16, 1, 0.3, 1)`); stratum rules draw left to right once. Hover on primary links: the label slides 4px right and a gold depth tick draws in front of it. Buttons: gold floods up from the bottom. Rows: a gold rule grows down the left edge and the content shifts in 6px. Logo: the ✦ turns a quarter.
- **Still at rest, on purpose:** inner pages do not move while you read; the tunnel carries the site's idle motion.
- Reduced motion: no entry motion, no rule drawing; every state still visible.

## Components

- **Tunnel tile:** the project's own site at 480px (`/tiles/s/`), a thin name bar, a notched corner for the launchpad (MetaDAO top-left, Star top-right; independent launches have no notch).
- **Flags:** icon + word + colour.
- **Coverage bars:** filled = evidence found; unchecked = dashed outline with "? Unknown".
- **Source mark:** every fact carries its source link and checked time, with a 24px hit area.
- Focus: 2px gold outline, 2px offset, everywhere.

## Decisions Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-12-03 | Initial design system created | /design-consultation from the owner's tunnel reference and the product rules in CLAUDE.md; ideas adopted from an independent "Specimen Descent" proposal: depth is time, mono ticker streaks, notched launchpad corner, shared tally strip |
| 2026-12-03 | Dark only, light theme retired | Evening use scene and the tunnel need a dark ground |
| 2026-12-03 | Tunnel tiles show screenshots of each project's own site | Owner asked for the projects' real look; dead or personal pages fall back to the type-only tile |
| 2026-12-03 | Tunnel ends by landing on the floor behind a figure on the blue dot, black void around, pages in a dock below | Owner found the left-side index low quality and unreadable; matches the reference video's ending |
| 2026-12-03 | Tiles are full-bleed screenshots (960x600) with a thin name bar; dead sites use their Star launch page | Owner wanted no solid-colour tiles and a denser, video-like tunnel |
| 2026-12-03 | No aurora sky | The purple streaks in the reference were the room around the monitor, not the site |
| 2026-12-03 | Blue retired: warm black, off-white text, one gold accent; Chivo + Chivo Mono replace the Instrument pair and JetBrains Mono | Owner found the blue "AI-looking" and the text tiring; palette and pairing dealt by taste-skill for a fintech product. The sections above still describe cobalt and the serif and need a rewrite. |
| 2026-12-03 | Discover is its own page: a column of project screenshots with the facts for the one in view pinned beside it; a Table toggle keeps the sortable list | Owner request; the logo goes to the tunnel, Discover to the wall |
| 2026-12-03 | Header holds five places; Coverage, Methodology, About and Corrections moved to the footer | Less to read on every page |
| 2026-12-04 | Lab paper: light pages, Archivo for all text, Discover index with cursor preview, project night band | Owner said the first pass still looked like the old site and chose the light direction |
| 2026-12-04 | Redesign around "core sample": bore heads, strata, Archivo display, settle motion; tunnel kept as is | Owner kept the tunnel and asked for everything else redesigned (/awwwards after a /jury score of 6.7). Fixes from the jury list folded in. |
