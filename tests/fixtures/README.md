# Test fixtures

Tests never touch the network. Each fixture is either **recorded** (a real response saved from the
source) or **synthetic** (hand-built). Synthetic files start with `SYNTHETIC_`.

| File | Kind | Why |
|---|---|---|
| `star/SYNTHETIC_api_projects.json` | synthetic | star.fun failed TLS verification from the build machine on 2 Dec 2026, so no response could be recorded. Uses the five field names confirmed in the research pass (`contract_address`, `developer_wallet`, `github_project`, `is_verified`, `team_manual`); `name`/`ticker` spellings are guesses. Values come from `seeds/star_test_cases.yaml`. |
| `metadao/SYNTHETIC_dexscreener_tokens.json` | synthetic | Edge cases only (several pairs per token, a non-metadao pool, an untracked mint). The real response is `http/dexscreener/tokens_batch.json`. |
| `http/<source>/*.json` | recorded | Real responses saved by `scripts/record_fixtures.py` (GitHub, DefiLlama, Apple, DexScreener, project sites, Solana RPC `getAccountInfo`). No API keys are ever recorded. |
| `tests/synthetic.py` | synthetic | Top holders (`getTokenLargestAccounts`, refused by every public RPC) and Helius-only methods (`getTokenAccounts`, `getTransactionsForAddress`). Shapes from the Solana and Helius docs. Re-record once a Helius key is set. |

Note: curl and the system browser on the build machine fail TLS for star.fun and DexScreener (the
macOS trust store), but Python's certifi bundle works, so the recorder can reach DexScreener.

Replace each synthetic file with a recorded response (same name minus `SYNTHETIC_`) once the source
is reachable and its terms allow it, then delete the synthetic one.
