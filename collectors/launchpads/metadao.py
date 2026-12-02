"""MetaDAO adapter.

Access method: NOT metadao.fi. MetaDAO's Terms of Service (updated 29 Jun 2026) prohibit using
"any robot, spider, or other automatic device, process, or means to access the Services", and the
site sits behind a Vercel bot checkpoint. So this adapter never requests metadao.fi.

Instead it confirms MetaDAO tokens through DexScreener's documented public API
(GET /tokens/v1/solana/{up to 30 comma-separated mints}), keeping pairs whose `dexId` is "metadao".
Which mints to check comes from the curated seed list. Treasury, runway and decisions will come from
onchain reads of MetaDAO's programs (Phase 2) or from an arrangement with MetaDAO, not scraping.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from collectors.launchpads.base import (
    JsonFetcher,
    LaunchpadAdapter,
    ListedProject,
    ListedRaise,
)

DEXSCREENER_TOKENS_URL = "https://api.dexscreener.com/tokens/v1/solana/{mints}"
COMPANY_URL = "https://metadao.fi/companies/{slug}"
BATCH = 30  # DexScreener's documented max addresses per request


def _chunks(items: list[str], n: int) -> Iterable[list[str]]:
    for i in range(0, len(items), n):
        yield items[i : i + n]


def parse_dexscreener_pairs(
    payload: Any, source_url: str, slug_by_mint: dict[str, str]
) -> list[ListedProject]:
    """Keep the deepest metadao pair per base token."""
    if not isinstance(payload, list):
        raise ValueError("unexpected DexScreener /tokens/v1 shape (expected a list of pairs)")
    best: dict[str, dict[str, Any]] = {}
    for pair in payload:
        if pair.get("chainId") != "solana" or pair.get("dexId") != "metadao":
            continue
        mint = (pair.get("baseToken") or {}).get("address")
        if not mint or mint not in slug_by_mint:
            continue
        liq = ((pair.get("liquidity") or {}).get("usd")) or 0
        prev = best.get(mint)
        if prev is None or liq > (((prev.get("liquidity") or {}).get("usd")) or 0):
            best[mint] = pair

    out = []
    for mint, pair in best.items():
        slug = slug_by_mint[mint]
        base = pair.get("baseToken") or {}
        out.append(
            ListedProject(
                launchpad="metadao",
                slug=slug,
                name=base.get("name"),
                ticker=(base.get("symbol") or "").upper() or None,
                mint_address=mint,
                launchpad_url=COMPANY_URL.format(slug=slug),
                source_url=source_url,
                extra={
                    "pair_address": pair.get("pairAddress"),
                    "pair_url": pair.get("url"),
                    "pair_created_at_ms": pair.get("pairCreatedAt"),
                },
            )
        )
    return out


class MetaDAOAdapter(LaunchpadAdapter):
    slug = "metadao"
    access_method = "DexScreener public API (dexId=metadao) for seeded mints; never metadao.fi"

    def __init__(self, slug_by_mint: dict[str, str], fetch_json: JsonFetcher | None = None):
        self.slug_by_mint = dict(slug_by_mint)
        self._fetch = fetch_json

    def _fetcher(self) -> JsonFetcher:
        if self._fetch is None:
            from collectors.http import HttpClient

            client = HttpClient()
            self._fetch = lambda url: client.get(url).json()
        return self._fetch

    def list_projects(self) -> list[ListedProject]:
        fetch = self._fetcher()
        out: list[ListedProject] = []
        for batch in _chunks(sorted(self.slug_by_mint), BATCH):
            url = DEXSCREENER_TOKENS_URL.format(mints=",".join(batch))
            out.extend(parse_dexscreener_pairs(fetch(url), url, self.slug_by_mint))
        return out

    def list_raises(self) -> list[ListedRaise]:
        # Raise data is published on metadao.fi (off limits) and in MetaDAO's onchain launch
        # accounts. Onchain reading lands with the Phase 2 onchain collector.
        return []

    def project_detail(self, key: str) -> ListedProject | None:
        """key = seed slug or mint address."""
        mint = (
            key
            if key in self.slug_by_mint
            else next((m for m, s in self.slug_by_mint.items() if s == key), None)
        )
        if mint is None:
            return None
        url = DEXSCREENER_TOKENS_URL.format(mints=mint)
        found = parse_dexscreener_pairs(self._fetcher()(url), url, {mint: self.slug_by_mint[mint]})
        return found[0] if found else None
