# UpNComing — logo usage (Degen Dig)

**Dig the Mole digs for the facts and pops up first.** He wears a miner's hard hat and shades. The logo is Dig plus the custom `upncoming` wordmark.

## Files

| Use | File |
|---|---|
| Main logo, light backgrounds | `svg/upncoming-horizontal.svg` |
| Main logo, dark backgrounds | `svg/upncoming-horizontal-on-dark.svg` |
| Stacked (square spaces) | `svg/upncoming-stacked.svg`, `-on-dark.svg` |
| Dig on his own | `svg/dig.svg`, `dig-on-dark.svg` |
| Poses | `svg/dig-wave.svg`, `dig-found.svg`, `dig-peek.svg` (+ `-on-dark`) |
| Wordmark only | `svg/upncoming-wordmark.svg`, `-on-dark.svg` |
| One colour (print, stamps, embroidery) | `svg/dig-black.svg`, `dig-reversed.svg`, `upncoming-horizontal-black.svg` |
| App icon (full bleed; iOS/Android round the corners) | `svg/app-icon.svg`, `app-icon-dark.svg`, `png/app-icon-1024.png` |
| X / Telegram / Discord profile picture | `png/x-profile-400.png` |
| Website icons | `web/` (favicon.ico, favicon.svg, PNGs, `site.webmanifest`, `head-snippet.html`) |
| Presentation board with mockups | `board/presentation.html`, `board/slides/*.png` |

## Colours

| Name | HEX | RGB | CMYK (approx.) | Role |
|---|---|---|---|---|
| Ink | #111014 | 17 16 20 | 15 20 0 92 | Outlines, text on light, dark backgrounds |
| Acid lime | #C8FF2E | 200 255 46 | 22 0 82 0 | Hard hat, lamp, wordmark on dark |
| Hot pink | #FF4FA3 | 255 79 163 | 0 69 36 0 | App-icon tile, nose, paws, the i-dot |
| Cobalt | #2F5BFF | 47 91 255 | 82 64 0 0 | Dig's body |
| Cream | #FFF7E8 | 255 247 232 | 0 3 9 0 | Light backgrounds, outlines on dark |
| Muzzle blue | #6F8BFF | 111 139 255 | 56 45 0 0 | Dig's muzzle only |
| Dirt | #6B4B2E | 107 75 46 | 0 30 57 58 | The hole and crumbs only |

The CMYK values are straight conversions. Proof them with a printer before a print run. No Pantone match has been chosen yet.

## Clear space and minimum size

- **Clear space:** keep a gap around the logo at least as tall as the `n` in the wordmark. For Dig on his own, the gap is the height of his hard hat.
- **Horizontal logo:** at least 140 px wide on screen, or 35 mm in print.
- **Dig on his own:** at least 48 px. Below 48 px, use the favicon cut (`svg/favicon.svg`, hard hat and shades only).
- **App icon:** the full icon down to 64 px, and the favicon cut below that.

## Backgrounds

- **Light:** cream or white. Use the standard files.
- **Dark:** Ink, or any colour that dark. Use the `-on-dark` files, which have cream outlines and a lime wordmark. Their backgrounds are transparent.
- **Photos or busy colour:** put the logo on an Ink or cream panel. Never place it directly on the photo.

## Poses

| Pose | Use it for |
|---|---|
| Pop up | The logo. Everywhere by default. |
| Wave | Hello, onboarding, the About page |
| Found one | "New raise spotted" alerts, new projects on Discover |
| Peek | Loading states, empty lists, 404 |

Dig shows that evidence was found. He never recommends a buy. Don't draw him with rockets, charts going up, "100x" or money bags (the site gives evidence, not advice).

## Don't

- Recolour Dig. The only exceptions are the one-colour files.
- Stretch, rotate or add shadows, glows or gradients.
- Take off the shades or the hard hat. Together they are the recognisable part.
- Retype the wordmark in a font. The letters are hand-drawn.
- Put the standard (ink-outline) files on dark backgrounds.

## Open items before launch

1. **Wordmark spacing.** The hand-drawn letters still need a final spacing pass, and their strokes need converting to filled shapes (outlines) in a vector editor.
2. **Site retheme.** `DESIGN.md` and `web/app/globals.css` still use the old black and gold. Moving the site to these colours is a separate job.
3. **Trademark.** Run a professional trademark search and a reverse image search before public launch.
4. **Board mockup URL.** The browser-tab mockup in `board/` shows `upncoming.com`. That domain is hard-coded in the skill's board script; the real domain is `upncoming.xyz`.
