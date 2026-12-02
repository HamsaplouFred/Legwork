# Receipts

The evidence layer for onchain startup raises on Solana: what's raising, and what can actually be
verified about it, with every fact linked to its source. Evidence, not advice. Full spec: `SPEC.md`.

**Status:** Phase 1 (skeleton, schema, real seed data, launchpad adapters).

## Setup (local, SQLite)

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env
.venv/bin/python -m collectors.cli migrate
.venv/bin/python -m collectors.cli seed
.venv/bin/python -m collectors.cli backfill seeds/evidence_2026-12-02.json
.venv/bin/python -m pytest
```

For Postgres, set `DATABASE_URL=postgresql+psycopg://...` in `.env` and `pip install "psycopg[binary]"`.

## Commands

| Command | What it does |
|---|---|
| `cli migrate` | Create or upgrade the schema (Alembic). |
| `cli seed` | Load `seeds/projects.yaml` + `seeds/star_test_cases.yaml`. Idempotent. |
| `cli backfill <file>` | Import a research pass as evidence rows. Re-runs add nothing new. |
| `cli adapter <metadao\|star> [--fixture F]` | Print what a launchpad adapter sees. |

## Layout

```
collectors/
  config.py db.py models.py logs.py http.py evidence.py   shared plumbing
  seed.py backfill.py cli.py
  launchpads/ base.py metadao.py star.py                  one adapter per launchpad
migrations/        Alembic (the only owner of the schema)
seeds/             curated, checked input data
tests/fixtures/    offline fixtures (see tests/fixtures/README.md)
```

### Adding a launchpad
Subclass `LaunchpadAdapter` in `collectors/launchpads/<slug>.py`, implement `list_projects()`,
`list_raises()` and `project_detail()`, add the launchpad to `LAUNCHPADS` in `collectors/seed.py`,
add a recorded fixture and tests, and record the access method and terms check below.

## Decisions

Simplest reasonable choices where the spec was open. Change any of them by editing here first.

1. **Repo location.** `receipts/` is its own git repo inside the working folder, kept apart from
   the unrelated `gstack/` checkout next to it.
2. **Python 3.11+.** The build machine has Python 3.11.4 and no 3.12. The code targets 3.11 syntax
   and CI runs 3.12, so it works on both.
3. **One schema, two databases.** SQLite locally and in tests, Postgres in production. Spec array
   columns (`flags.evidence_ids`, `alert_subscriptions.events`, `embed_sites.allowed_origins`) are
   JSON columns. Enum-like columns are strings validated in code. All timestamps are UTC.
4. **Alembic owns the schema.** The web app (Phase 5) will read with plain SQL rather than Drizzle,
   so there is only one place migrations come from.
5. **Columns added beyond section 4:**
   - `evidence.last_checked_at`: the unique key `(project_id, key, content_hash)` means a re-check
     that finds the same value adds no row, so "checked X ago" needs its own column. `fetched_at`
     stays as "first seen".
   - `projects.deployer_wallet`, `projects.launchpad_verified`: from `star_test_cases.yaml`. Both are
     launchpad claims for the onchain collector to confirm.
   - `projects.curator_notes`: the seed `notes`. Things to check, never shown as evidence.
   - `raises.raised_usd`: amount the project accepted, needed for the `below_raise` flag.
6. **Seed merge.** Four slugs appear in both seed files. `projects.yaml` wins on any field it sets;
   `star_test_cases.yaml` only fills empty fields. Repos and team are merged.
7. **People are never merged on a name alone.** They match on a published GitHub or X handle, or on
   the same name within the same project. `is_anonymous` stays empty (Unknown): it is never inferred.
8. **Backfill mapping** (full table in `collectors/backfill.py`):
   - MetaDAO runway is stored as a **claim** (company-reported). Market, holder, raise and authority
     figures are **checks** sourced to the URLs in the research file.
   - `valuation` is stored as `market.valuation_usd`, not as FDV, because the file doesn't say which
     it is. The Phase 2 market collector records FDV directly.
   - Token authority notes use the Solana Explorer page for the mint as their source link, because the
     research pass read them over RPC and the explorer is where a reader can check them.
   - The research pass's free-text `flags` and `team` lines are not imported. They are curator notes
     (one is close to price commentary), and Phase 3 computes flags from rules. Values without a
     source, such as "None found." traction, are not imported either, so they show as Unknown.
   - Research-pass scores go into `coverage_scores` with `version: v1-research-pass`, so Phase 3 can
     compare v2 against them.
9. **Launchpad access (checked 2 Dec 2026):**
   - **MetaDAO: no scraping.** The Terms of Service (updated 29 Jun 2026) forbid using "any robot,
     spider, or other automatic device… to access the Services… including monitoring or copying",
     and metadao.fi sits behind a Vercel bot checkpoint. The adapter instead confirms MetaDAO tokens
     through DexScreener's public token API (`dexId: metadao`) for the seeded mints, and never calls
     metadao.fi. Raises, treasury and decisions need onchain reads of MetaDAO's programs (Phase 2) or
     written permission or an API from MetaDAO. *Owner decision needed.*
   - **Star: undocumented `GET /api/projects`.** Live fetching is off (`STAR_LIVE_FETCH=false`). The
     terms could not be read because star.fun failed TLS certificate verification from the build
     machine, in both curl and a browser. Turn it on only after reading the terms or getting a yes
     from the Star team.
   - **DexScreener:** documented public API. The rate limit and terms still need re-checking when the
     site is reachable; it failed the same TLS check from the build machine.
10. **Fixtures.** Because of the TLS failures, both adapter fixtures are **synthetic**, built from the
    confirmed field names and seed values. They are labelled `SYNTHETIC_` and should be replaced with
    recorded responses (`tests/fixtures/README.md`).
11. **Star raises.** `list_raises()` returns nothing for both adapters until a real response shows
    the raise fields. Guessing field names would put made-up data on the calendar.
12. **HTTP.** One client (`collectors/http.py`) with a descriptive User-Agent, exponential backoff on
    429/5xx, `Retry-After` support and an on-disk dev cache.

## Rules this code enforces
Every evidence row has a `source_url` and a timestamp. Claims and checks are separate (`kind`).
Missing values stay missing. No personal data beyond public, role-related links.
