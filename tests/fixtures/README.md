# Test fixtures

Tests never touch the network. Each fixture is either **recorded** (a real response saved from the
source) or **synthetic** (hand-built). Synthetic files start with `SYNTHETIC_`.

| File | Kind | Why |
|---|---|---|
| `star/SYNTHETIC_api_projects.json` | synthetic | star.fun failed TLS verification from the build machine on 2 Dec 2026, so no response could be recorded. Uses the five field names confirmed in the research pass (`contract_address`, `developer_wallet`, `github_project`, `is_verified`, `team_manual`); `name`/`ticker` spellings are guesses. Values come from `seeds/star_test_cases.yaml`. |
| `metadao/SYNTHETIC_dexscreener_tokens.json` | synthetic | api.dexscreener.com failed TLS verification from the build machine. Follows DexScreener's `/tokens/v1` pair shape; liquidity/volume values come from `seeds/evidence_2026-12-02.json`. |

Replace each synthetic file with a recorded response (same name minus `SYNTHETIC_`) once the source
is reachable and its terms allow it, then delete the synthetic one.
