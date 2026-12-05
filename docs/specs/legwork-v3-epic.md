---
status: DRAFT
spec_issue_number: none (no git remote yet)
date: 2026-12-03
sources: LegWork v3 plan (pasted 2026-12-03), grilling Q1–Q25, docs/memos/legwork-launch-test.md
---

# Epic: LegWork v3

## Context

Receipts v2 is built through phase 6 (collectors, flags, coverage bars, AI summaries, site, cron) but has never been deployed, and no investor has used it. The v3 plan renames it LegWork and adds discovery, alerts and post-raise tracking. Office hours found no investor demand evidence yet, so v3 starts with a **launch test**: ship what exists and watch 5 people who have put money into a MetaDAO or Star raise use it by 17 Dec 2026. Before anything goes public, a few published rules have to be fixed, because the X threads will quote the flags under the founder's name.

**Update (2026-12-05):** the launch test is **cancelled**: the 17 Dec and 31 Dec dates no longer gate anything, and "Gated" children below are simply next in line. The site's scope is every early startup token on Solana, on any launchpad or none (`launchpad: independent`), not only MetaDAO and Star; discovery now also finds tokens from X leads (part of #4). Other chains are later and not shown on the site yet. See `SPEC.md` §1 "Scope".

## Child issues

| # | Title | Priority | Effort | Status | Depends on |
|---|-------|----------|--------|--------|------------|
| 1 | Launch-test release: rename, rule fixes, deploy | Critical | ~2.5 days | **Ready** | none |
| 2 | Change engine (`change_event` from DB diffs, Q10) | Gated | M | Outline | 31 Dec CONTINUE |
| 3 | Telegram bot + public channel (Q11, Q12, Q19) | Gated | M | Outline | #2 |
| 4 | Launchpad registry + onchain discovery + identity check (Q3, Q4, §5) | Gated | L | Outline | 31 Dec CONTINUE |
| 5 | `raise.price_per_token` from onchain sale reads (Q9) | Gated | M | Outline | #4 |
| 6 | Light/deep checks + max ages + 90-day demotion (Q13, Q14) | Gated | M | Outline | #4 |
| 7 | Market overview + coverage page (Q24) | Gated | S | Outline | #2, #5 |
| 8 | Holder labelling + concentration grey rule (Q15) | Gated | M | Outline | #4 |
| 9 | Founder history, leads, corrections disputes (Q16, Q20, Q22, Q23) | Gated | M | Outline | #4 |
| 10 | X adapter (deferred, Q7) | Deferred | ? | Not specced | after launch |
| 11 | Money: widget, API, Pro (Q25 gate) | Deferred | ? | Not specced | 500 WAU / 1,000 TG subs / written launchpad request |

"Gated" children get written in full only if the 31 Dec 2026 check says CONTINUE. If it says change direction (launchpad- and founder-first), #4 and a Star embed move to the front, and #2/#3 wait.

## Dependency graph

```
#1 Launch-test release ──> [17 Dec: 5 watched sessions] ──> [31 Dec: KILL/CONTINUE]
                                                               │
                         ┌──────────────── CONTINUE ───────────┤
                         v                                     v
                  #2 Change engine ──> #3 Telegram      #4 Registry + discovery
                         │                                ├──> #5 Raise price ──┐
                         └────────────────────────────────┼──> #6 Light/deep    ├──> #7 Overview
                                                          ├──> #8 Holders       │
                                                          └──> #9 Founder hist. ┘
```

**Why this order:** #1 is the only work that serves the test. #2 comes before #3 because alerts, digest and "what changed" must all read one event stream (Q10). #4 comes before #5–#9 because they all need confirmed mints and deployers from the registry.

## Definition of done (epic)

1. #1 is live and its acceptance criteria pass.
2. The 31 Dec 2026 KILL/CONTINUE result is written into `docs/memos/legwork-launch-test.md`.
3. Each gated child that is started has its own full spec in `docs/specs/` before any code is written.

---

# #1 Launch-test release: rename, rule fixes, deploy

## Context

Investors recruited through X threads will land on this site between now and 17 Dec. Today it would show them a red flag on 24 of 40 projects for having no DEX pool, a "below raise" flag computed from FDV, unknown runway scored as zero, and a home page ranked like a leaderboard. All four break published v3 rules (§8.1–§8.3, §12). This issue fixes them, renames what users see, and deploys.

## Current state (verified 2026-12-03 against `receipts.db` and source)

| Item | Today | v3 rule | Gap |
|------|-------|---------|-----|
| Name users see | "Receipts" in 12 strings across `web/app/layout.tsx`, `about/page.tsx`, `methodology/page.tsx`, `corrections/page.tsx` | "LegWork" (Q2) | Rename |
| `no_market` (`collectors/flags/rules.py:297`, registered red at `:466`) | Red on **24 of 40** projects incl. Trace | "No market yet" is its own neutral state (§8.2) | New `info` colour |
| `below_raise` (`rules.py:244`) | `fdv < raised`; triggered on 5: avici, loyal, ordr, play-playu3pk, star-stargwr5 | Two separate measures (§8.3, Q9) | Split |
| "Trading below raise" filter (`web/lib/data.ts:217`, `web/components/ProjectsTable.tsx:17,21,36,79`) | Reads `below_raise` | n/a | Would silently match nothing after the split |
| `RUNWAY_SHORT_MONTHS` (`rules.py:21`) | 6 | under 9 (§8.1) | Change; **0 projects change state** (1609sat 5.0 and ordr 4.0 already red; loyal 9.0 is not < 9) |
| Unknown runway bar (`collectors/scoring/coverage.py:89`) | Scored 0 on 27 of 40 | Unknown shown as unknown (§8.2) | Nullable scores |
| Home sort (`rank()` at `web/lib/data.ts:225`, called from `web/app/page.tsx:80`; caption at `web/components/ProjectsTable.tsx:92`) | By coverage total, then traction, red count, liquidity. No sort controls exist in the UI | By raise date; no leaderboard (§8.2) | Change `rank()` |
| Python consumers of scores/colour | `collectors/flags/run.py:42` (`sort_key`), `:98-102` (`ranking_table` formats ints), `collectors/ai/summarize.py:145,165` (sends `color` and `score` to the AI) | n/a | Would crash on `None`; AI would get `info`/`null` unexplained |
| Colour handling (`web/lib/data.ts:163`) | Any non-green colour becomes `"red"` | n/a | Would turn `info` red; must change |
| Methodology version | None anywhere | Versioned with change log (§4, Q21) | Add |
| Onchain treasury evidence (`treasury.onchain:*`) | 0 rows (no labelled treasury accounts, no RPC run) | n/a | "Market cap vs treasury" shows Unknown for all 40 at launch; expected |
| Deploy | No `web/.vercel`, no git remote | Live (memo) | Deploy |

## Proposed change

### 1. Third flag colour: `info`

- `Rule.color` (`rules.py:45`) accepts `"red" | "green" | "info"`.
- `info` flags never count in red or green totals (`web/app/p/[slug]/page.tsx:23,476-477`, `web/app/compare/page.tsx:23-24`, `web/lib/data.ts:209-210`) and never feed `sort_key` red-flag counts (`coverage.py:149`, `run.py:38`).
- Rendering: add `info: { true: { icon: "•", label: "Note", cls: "text-muted" }, false: { icon: "○", label: "note checked, not found", cls: "text-muted" } }` to `STATUS` (`web/components/ui.tsx:77`). The `FlagList` sort (`ui.tsx:86`) orders red, then green, then info, then `RULE_ORDER`. Compare page (`compare/page.tsx:79-81`) renders info with "• " and sr-only "Note: ".
- `web/lib/data.ts:163` maps colour explicitly: `"green" | "red" | "info"`. An unknown value throws at build time rather than defaulting to red.
- `web/lib/rules.ts` type becomes `"red" | "green" | "info"` (regenerated by `scripts/export_rules.py`).
- `/methodology` lists a third group: "Notes (neutral)".

### 2. Rule changes

Rule registration (`rules.py:443-485`): add `INFO: list[Rule] = [no_market, mcap_below_treasury]` after `GREEN`, and set `RULES = RED + GREEN + INFO`. `RULE_ORDER` export follows that order. In `tests/test_flags.py:354-368`, remove `no_market` and `below_raise` from `spec_red`, add `below_raise_price`, and add a `spec_info` set asserted against `r.INFO`.

`info` flags are excluded from the red, green **and** unknown counts (`run.py:77`, `data.ts:209-211`), so the per-project unknown count goes up by 1 (`below_raise_price`), not 2.

| Rule id | Colour | Title | Logic |
|---------|--------|-------|-------|
| `no_market` (renamed title) | info | "No market yet" | unchanged logic |
| `below_raise` → **removed**, replaced by: | | | |
| `below_raise_price` | red | "Trades below the raise price" | Needs `raise.price_per_token` (#5). Until then always returns `unknown("Raise price per token not known yet")`. |
| `mcap_below_treasury` | info | "Valued below its treasury" | `fdv < treasury_stable_usd`, where `treasury_stable_usd` = sum of `stable_usd` across `treasury.onchain:*` evidence. Unknown if FDV or no onchain treasury evidence. `shortcut: counts stablecoins only and ignores SOL held, so it understates the treasury and fires less often; upgrade when a price source for SOL is added.` |
| `runway_short` | red | unchanged | `RUNWAY_SHORT_MONTHS = 9` |

Why `mcap_below_treasury` is `info`, not red: being valued below your cash can read as good or bad, and calling it either way is the speculation §12 forbids.

New metric in `collectors/flags/metrics.py`: `treasury_stable_usd(v) -> Metric` (ids of every `treasury.onchain:*` item used).

The "Trading below raise" filter is **removed** (`data.ts:217` `belowRaise` field, `ProjectsTable.tsx:17,21,36,79`, `web/lib/types.ts` field). It returns with #5, when `below_raise_price` can be known. Existing tests that name `below_raise` (`tests/test_flags.py:121,351`, `tests/test_scoring.py:148`) move to the new rule ids.

AI summaries (`collectors/ai/prompts.py`), three edits:
- `:24`: "red and green flags" becomes "red and green flags, plus neutral `info` notes. Never describe an `info` note as good or bad."
- `:15`, `:22`, `:46`: change "Receipts" to "LegWork".
- `:12`: bump `PROMPT_VERSION` to `"2026-12-03.1"` (the comment at `:4` requires this; it is part of the evidence hash, so every summary regenerates on the next run).
- `:47`: "from coverage bars at 0 with no evidence" becomes "from coverage bars with a score of `null` (unknown). A bar at 0 was checked and nothing was found; it is not an unknown."

`summarize.py:145,165` pass values through unchanged.

### 3. Nullable coverage scores

- `Card.set` takes `score: int | None`. `None` means unknown, with its reason kept.
- `Card.total` sums known scores only. `scores_json` stores `null` for unknown. `CoverageScore.total` stays an int (sum of known).
- Exactly these branches become `None` (all others keep their ints):
  - `score_runway`, `not r.known` (`coverage.py:89`): reason "Runway unknown".
  - `score_traction`, `coverage.py:54`: split `not t.known` → `None`, "No usage evidence checked yet"; `t.value == 0` stays 0, "No usage evidence found".
  - `score_safety`, `coverage.py:117` ("Token authorities not checked") → `None`.
  - `score_market`: when `not liq.known and not h.known` → `None`, "Market not checked yet"; otherwise unchanged.
  - `score_build` final `else` stays 0: it means "checked, nothing found".
- `sort_key` (`coverage.py:149`) takes `traction: int | None` and treats `None` as 0. It's used only for internal ordering, never shown.
- `ranking_table` (`run.py:98-102`) prints `?` for `None`.
- `collectors/backfill.py:324` (v1 historical rows) is left unchanged.
- `web/lib/types.ts:27`: `scores: Record<Category, number | null>`. `CoverageBars` (`web/components/ui.tsx:39-52`) draws a grey bar labelled "Unknown" for `null`.
- For `null`, `CoverageBars` renders both segments in the grey style, with `title` and `aria-label` set to "`<Label>`: unknown" (e.g. "Runway: unknown") instead of `ui.tsx:55`'s "`${s} of 2`".
- `web/lib/data.ts:143` and `:361` currently run `Number(s[c] ?? 0)`, which turns `null` back into 0. Both become `s[c] == null ? null : Number(s[c])`.
- The coverage scorecard `VERSION` stays `"v2"` (`coverage.py`), because the web reader filters on it (`data.ts:141,359`). The methodology version (§5) is what records the rule change.
- `/methodology` `BARS` table (`web/app/methodology/page.tsx:13-15`): the Runway 0 cell becomes "Under 9 months" and the Safety 0 cell becomes "Active freeze authority or an unresolved incident". Add a sentence under the table: "A grey bar means not checked or not reported. It is unknown, not zero, and it is left out of the total."
- `rank()` (`web/lib/data.ts:225`) no longer reads scores (see §4).

### 4. Default sort

`rank()` at `web/lib/data.ts:225` sorts by raise date only. `raiseDate` for a project = `MAX(COALESCE(raises.ends_at, raises.starts_at))` over all its raises, else `projects.launch_date`, else `null`. Newest first, so upcoming raises with future dates come first, which is intended: the hook is "what's raising now". Rows with `null` go last, then alphabetical by name. Worked example: A has raises ending 2026-10-01 and 2026-12-20 → 2026-12-20. B has no raises and launch_date 2026-11-05 → 2026-11-05. C has nothing → null. Order: A, B, C. Add `raiseDate: string | null` to `ProjectSummaryRow` (`web/lib/types.ts`), filled in `data.ts` next to `launchDate`. No sort controls are added. The caption at `ProjectsTable.tsx:92` becomes: "Sorted by raise date. Bars measure how much evidence exists, not quality."

### 5. Methodology version

- `METHODOLOGY_VERSION = "3.0"` in `collectors/flags/rules.py`, exported to `web/lib/rules.ts`.
- `web/app/methodology/page.tsx:56`: replace "The total is only used to sort the list. Ties go to more traction, then fewer red flags…" with "The list is sorted by raise date. Bars are never added up into a ranking." (eng review factual correction)
- `/methodology` shows "Methodology v3.0, 3 Dec 2026" plus a change log listing: `info` colour added, `no_market` neutral, `below_raise` split, runway 6→9, unknown bars grey.
- No database column records the version: `run.py:61` deletes and rewrites every flag row on each run, so live flags are always current (eng review D1).

### 6. Rename

Replace "Receipts" in user-visible strings with "LegWork": `layout.tsx` (4), `about/page.tsx` (4), `corrections/page.tsx` (2), `methodology/page.tsx` (2). Internal identifiers (package `receipts_collectors`, DB name, repo dir) stay (Q2). Update the README title line only.

### 7. Deploy

Follow README "Deploy" (Neon free, Cloudflare Workers paid plan at $5/month, GitHub Actions secrets) on the `*.workers.dev` URL. Needs from the owner: a GitHub private repo, a Neon `DATABASE_URL`, a Helius paid-tier `HELIUS_API_KEY` (Q5), `ANTHROPIC_API_KEY`. Run `migrate`, `seed`, all collectors, `flags`, `summaries` against Neon before the first public link.

## Acceptance criteria

1. `grep -rI Receipts web/app web/components collectors/ai` finds 0 matches.
2. After `flags` runs on the seeded DB: `no_market` rows have `color='info'`; 0 projects have a triggered red `no_market`; `/p/trace-trchfhqr` shows a "No market yet" row with the "•" icon, the "Note" label and `text-muted` styling.
3. No `below_raise` rows exist after recompute; `below_raise_price` is Unknown for all 40 projects; `mcap_below_treasury` is Unknown for all 40 (no onchain treasury evidence yet).
4. `runway_short` is triggered for exactly 1609sat and ordr; loyal (9.0) is not triggered.
5. Coverage `runway` is `null` (not 0) for the 27 projects with "Runway unknown", and their bar renders grey with the text "Unknown". `python -m collectors.cli flags` completes without error and its ranking table shows `?` for those bars.
6. The home table's first row is the project with the latest raise date; with JS disabled the server render shows the same order. The "Trading below raise" filter is gone.
6a. A project page with a triggered `info` flag renders it with "•" and the label "Note", and the page does not throw (covers `STATUS` lookup).
6b. `tests/test_summaries.py` asserts the prompt in `collectors/ai/prompts.py` mentions `info` notes and treats `null` (not 0) as unknown.
7. Red flag counts on project, compare and home pages exclude `info` flags.
8. `/methodology` shows "v3.0" and the 5-item change log.
8a. CI fails when `web/lib/rules.ts` differs from the output of `scripts/export_rules.py` (D2).
8b. `tests/test_flags_golden.py` passes: after recompute on the seeded DB, `(project, rule_id, triggered)` for every rule #1 does not change matches `tests/fixtures/flags_golden.json`, captured before any code change (D3).
9. `/api/health` on the deployed URL returns 200 with `"status": "ok"`.
9a. Before any public link is shared, the owner reads the regenerated summaries for trace-trchfhqr, loyal and umbra and confirms none describes an `info` note as a red or green flag or a `null` bar as zero (manual; eng review test gap).
10. Each new or changed test states `protects=…; fails_when=…; no_claim=…`.
11. Existing suites pass: `.venv/bin/pytest` (SQLite and, in CI, Postgres) and `bun test` in `web/`, with no tests deleted.

## Testing plan

| Layer | What | Count |
|-------|------|-------|
| Unit (py) | `no_market` registered as info; `mcap_below_treasury` true/false/unknown; `below_raise_price` unknown; `treasury_stable_usd` sums and ignores SOL; runway 8.9 → red, 9.0 → not red | +7 |
| Unit (py) | `Card` with `None`: total skips it; JSON has `null`; `sort_key` treats `None` traction as 0 (equal to a 0 score) | +3 |
| Unit (py), changed | `tests/test_scoring.py:46,67,93,103` assert `== 0` for an empty view (market, runway, safety, traction); each becomes `is None`. Report each as a changed test under rule 3 | 4 changed |
| Unit (ts) | `data.ts` keeps `null` scores (`:143`, `:361`); `rank()` order matches the worked example in §4 | +2 |
| Unit (ts) | `data.ts` colour mapping (info stays info; unknown colour throws); red count excludes info | +3 |
| Integration (py) | Seed → flags → assert criteria 2–5 on the real seeded DB | +1 |
| Regression (golden) | Capture `(slug, rule_id, triggered)` for the 23 unchanged rules on the seeded DB into `tests/fixtures/flags_golden.json` **before** editing code; `tests/test_flags_golden.py` recomputes and asserts equality | +1 |
| CI | `.github/workflows/ci.yml`: `python scripts/export_rules.py && git diff --exit-code web/lib/rules.ts` | +1 step |
| E2E | Load `/`, `/p/trace-trchfhqr`, `/methodology` on the preview: first row, grey chip, version text | +1 (Playwright or `/qa`) |

Update the existing `test_flags.py` fixtures for `below_raise` (`:121`) and `no_market` (`:169`, `:316`) to the new rules. Report each changed fixture on its own line.

## Rules for the implementing agent

1. Acceptance criteria are the `protects / fails_when / no_claim` profile of each test: the observable it protects, the wrong result it rejects, and what green does not prove. Never "make the tests pass".
2. Real code and real tests land in the same change; a placeholder, a stub assertion or a test deferred to a follow-up is not done.
3. Any change to a test, validator, CI step, timeout, tolerance, threshold, snapshot or suppression pragma is reported on its own line in your summary with its justification, before any other result.
4. A reported command names the command and its observed result (exit status, counts, the failing line); a command you did not run is not reported, and stderr is never silenced in a command you cite.
5. Your report is a claim until the parent re-executes it: say what you verified, what you reused, and what you could not check.

## Rollback plan

Flags and coverage are recomputed from evidence on every run; nothing in evidence is changed. Revert the commit and re-run `flags` (no migration in #1). Cloudflare: `bunx wrangler rollback` to the previous Worker version.

## Effort estimate

| Part | Effort |
|------|--------|
| `info` colour end to end (py + ts + UI) | 3h |
| Rule split + treasury metric + runway constant | 3h |
| Nullable coverage scores (py + ts + bars) | 4h |
| Default sort | 1h |
| Methodology version constant + page | 0.5h |
| Golden regression test + CI drift check | 1.5h |
| Rename | 0.5h |
| Tests | 4h |
| Deploy + first full collector run on Neon (owner supplies keys) | 3h |
| **Total** | **~20h (~2.5 days)** |

## Files reference

| File | Change |
|------|--------|
| `collectors/flags/rules.py:21,45,244,297,463,466` | Constant, colour type, rule split, `no_market` colour, version |
| `collectors/flags/metrics.py` | Add `treasury_stable_usd` |
| `collectors/flags/run.py:42,64-72,77,79-85,98-102` | `None`-safe `sort_key`; exclude info from counts (:77); `ranking_table` |
| `collectors/scoring/coverage.py:30,37,54,89,98-104,117,149` | Nullable scores, total, the four `None` branches, `sort_key` |
| `collectors/ai/prompts.py:24,46,47` | `info` notes, rename, unknown = `null` |
| `tests/fixtures/flags_golden.json`, `tests/test_flags_golden.py` | New (D3) |
| `.github/workflows/ci.yml` | rules.ts drift step (D2) |
| `scripts/export_rules.py` | Export `info` and version |
| `web/lib/rules.ts` | Regenerated |
| `web/lib/types.ts:27` + `ProjectSummaryRow` | Nullable scores; add `raiseDate`, drop `belowRaise` |
| `web/lib/data.ts:143,163,209-210,217,225-233,361` | Keep `null` scores, colour mapping, red/green counts, drop `belowRaise`, `rank()` by raise date |
| `web/app/methodology/page.tsx:13-15` | `BARS` wording for unknown |
| `web/components/ui.tsx:39-52,77,86,117` | Grey bar, `STATUS.info`, chip order |
| `web/components/ProjectsTable.tsx:17,21,36,79,92` | Remove below-raise filter, caption |
| `web/app/p/[slug]/page.tsx:23,476-477` | Red counts exclude info |
| `web/app/compare/page.tsx:23-24,79-81` | Same, info rendering |
| `web/app/methodology/page.tsx:95-99` | Third group, version, change log |
| `web/app/layout.tsx`, `about/page.tsx`, `corrections/page.tsx` | Rename |
| `tests/test_flags.py:121,169,316,351,354`, `tests/test_scoring.py:148`, `tests/test_summaries.py`, `tests/test_migrations.py`, `web/lib/lib.test.ts` | Tests |

## Out of scope

- `web/lib/data.ts:135` loads all `coverage_scores` history on each home render (58 rows today, about 15K/year at daily runs). Revisit when the table passes 10K rows. (eng review, deferred)
- `raise.price_per_token` collection (#5). `below_raise_price` ships as Unknown.
- Labelling treasury accounts for the 40 projects (#8 / editorial). `mcap_below_treasury` ships as Unknown.
- Domain and handles (follow-up when the owner has them; one env change).
- Telegram, change engine, registry, overview, X.
- Renaming internal identifiers.
- Other chains (Base, Robinhood Chain, etc.): wanted later; nothing about them on the site until the owner decides (2026-12-05).

---

## Eng review record (/plan-eng-review, 2026-12-03, target: #1)

Outside voice: unavailable (Codex not installed). Design-twice: n/a, because #1 adds no new module or boundary.

## Decision ledger

### R1: methodology_version column (structure)
Finding: 1, INFORMATIONAL, 9/10, collectors/flags/run.py:61, eng review
Plan baseline: §5 adds `methodology_version` to `flags` and `coverage_scores` + migration 0002 + migration test
Runtime evidence: run.py:61 deletes and rewrites all flags per project on every run; no planned reader of the column
Comparison grid: | Choice | Current | A Smaller | B Original | — | R1 column | planned | dropped: constant only | kept |
Question D1: Drop the methodology_version column and migration?
State: approved
Actual answer: A) Drop it (user, 2026-12-03)
Accepted scope: constant only; no column, migration or migration test
History: none

### R2: rules.ts drift check
Finding: 2, INFORMATIONAL, 9/10, scripts/export_rules.py:21, eng review
Plan baseline: none
Runtime evidence: no CI or test reference to export_rules (grep .github tests: 0)
Comparison grid: | R2 | none | A: CI step runs export_rules then `git diff --exit-code web/lib/rules.ts` | B: none |
Question D2: Add a CI check that rules.ts matches rules.py?
State: approved
Actual answer: A) Add CI check (user, 2026-12-03)
Accepted scope: ci.yml step regenerating rules.ts with git diff --exit-code
History: none

### R3: regression coverage for unchanged rules (iron rule)
Finding: 4, CRITICAL, 8/10, collectors/flags/rules.py (23 unchanged rules), eng review
Plan baseline: tests cover changed rules only
Runtime evidence: 40 seeded projects × 26 rules currently in `flags`
Comparison grid: | R3 | none | A: golden snapshot test | B: spot-check 5 projects |
Question D3: How to cover unchanged rules?
State: approved
Actual answer: A) Golden snapshot (user, 2026-12-03)
Accepted scope: flags_golden.json captured before code changes + test_flags_golden.py
History: none

Approval readiness: PASS (R1 D1 A, R2 D2 A, R3 D3 A; user answers 2026-12-03)

Scope Challenge result: scope accepted as-is (smaller arrangement preserves scope).

## Implementation Tasks
1. Capture `tests/fixtures/flags_golden.json` from the seeded DB (before any code change).
2. Rules: INFO list, `no_market`→info, `below_raise` split, `treasury_stable_usd`, runway 9, `METHODOLOGY_VERSION`.
3. Coverage: four `None` branches, `total`, `sort_key`, `ranking_table`.
4. Regenerate `rules.ts`; add the CI drift step.
5. Web: colour map, null scores, `STATUS.info`, `rank()` by raiseDate, remove below-raise filter, bars, methodology page.
6. AI prompt edits + `PROMPT_VERSION` bump.
7. Rename strings.
8. Tests per plan; full suites green.
9. Deploy (owner keys) + manual summary check (9a).

## GSTACK REVIEW REPORT
| Item | Result |
|---|---|
| Target | #1 Launch-test release |
| Mode | FULL_REVIEW |
| Scope findings | 4 (1 factual fix applied, 3 decided: D1 drop column, D2 CI check, D3 golden test) |
| Section issues | 1 (test gap: LLM summary quality, handled by manual check 9a) |
| Critical gaps | 0 open (regression gap closed by D3) |
| Unresolved decisions | 0 |
| Outside voice | unavailable (Codex not installed) |
| Deferred | coverage_scores history load (Out of scope) |
