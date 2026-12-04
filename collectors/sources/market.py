"""2d. Market: DexScreener batch lookup (GET /tokens/v1/solana/{up to 30 mints}, 300 req/min).

Exact numbers go to `token_snapshots` (one row per project per hour). Evidence rows get the facts a
reader cites, with figures rounded to 2 significant figures so hourly runs don't add a row for
every small move. "No pool found" is recorded as evidence too.
API docs and terms: https://docs.dexscreener.com/api/reference (checked 2 Dec 2026).
"""

from __future__ import annotations

from typing import Any

from collectors.evidence import latest_values
from collectors.models import Project, TokenSnapshot
from collectors.sources.base import Collector, Context, Skip, round_sig

NAME = "market"
URL = "https://api.dexscreener.com/tokens/v1/solana/{mints}"
BATCH = 30
SOURCE_URL_MAX = 1024  # evidence.source_url is String(1024)


def cite_url(mints: list[str]) -> str:
    """The lookup URL for as many of `mints` (sorted) as fit in the source_url column."""
    kept: list[str] = []
    for mint in sorted(mints):
        if len(URL.format(mints=",".join([*kept, mint]))) > SOURCE_URL_MAX:
            break
        kept = [*kept, mint]
    return URL.format(mints=",".join(kept))


def _f(x: Any) -> float | None:
    try:
        return float(x) if x is not None else None
    except (TypeError, ValueError):
        return None


def pairs_by_mint(payload: Any) -> dict[str, list[dict[str, Any]]]:
    if not isinstance(payload, list):
        raise ValueError("unexpected DexScreener /tokens/v1 shape (expected a list of pairs)")
    out: dict[str, list[dict[str, Any]]] = {}
    for pair in payload:
        if pair.get("chainId") != "solana":
            continue
        mint = (pair.get("baseToken") or {}).get("address")
        if mint:
            out.setdefault(mint, []).append(pair)
    return out


def summarise(pairs: list[dict[str, Any]]) -> dict[str, Any]:
    """Market facts for one token from all its pairs where it is the base token."""
    if not pairs:
        return {"pool_found": False}
    best = max(pairs, key=lambda p: _f((p.get("liquidity") or {}).get("usd")) or 0)
    total_liq = sum(_f((p.get("liquidity") or {}).get("usd")) or 0 for p in pairs)
    total_vol = sum(_f((p.get("volume") or {}).get("h24")) or 0 for p in pairs)
    return {
        "pool_found": True,
        "pair_count": len(pairs),
        "dex_ids": sorted({p.get("dexId") for p in pairs if p.get("dexId")}),
        "best_pair": {
            "dex_id": best.get("dexId"),
            "pair_address": best.get("pairAddress"),
            "url": best.get("url"),
        },
        "price_usd": _f(best.get("priceUsd")),
        "liquidity_usd": total_liq,
        "volume_24h_usd": total_vol,
        "fdv_usd": _f(best.get("fdv")),
        "market_cap_usd": _f(best.get("marketCap")),
        "pair_created_at_ms": min((p.get("pairCreatedAt") or 0) for p in pairs) or None,
    }


def evidence_value(s: dict[str, Any]) -> dict[str, Any]:
    if not s["pool_found"]:
        return {"pool_found": False}
    return {
        "pool_found": True,
        "pair_count": s["pair_count"],
        "dex_ids": s["dex_ids"],
        "best_pair": s["best_pair"],
        "liquidity_usd": round_sig(s["liquidity_usd"]),
        "volume_24h_usd": round_sig(s["volume_24h_usd"]),
        "fdv_usd": round_sig(s["fdv_usd"]),
    }


class MarketCollector(Collector):
    name = NAME

    def __init__(self) -> None:
        self._pairs: dict[str, list[dict[str, Any]]] = {}
        self._fetched: set[str] = set()

    def _deployer_mints(self, ctx: Context, project: Project) -> list[str]:
        value = latest_values(ctx.session, project.id, "token.deployer_mints").get(
            "token.deployer_mints"
        )
        return list((value or {}).get("other_mints") or [])

    def prepare(self, ctx: Context, projects: list[Project]) -> None:
        self._pairs, self._fetched = {}, set()
        mints = {p.mint_address for p in projects if p.mint_address}
        # also the other tokens each deployer created (for the deployer_dead_tokens flag)
        for p in projects:
            mints.update(self._deployer_mints(ctx, p))
        mints = sorted(mints)
        for i in range(0, len(mints), BATCH):
            batch = mints[i : i + BATCH]
            payload = ctx.http.get(URL.format(mints=",".join(batch))).json()
            for mint, pairs in pairs_by_mint(payload).items():
                self._pairs.setdefault(mint, []).extend(pairs)
            self._fetched.update(batch)

    def collect(self, ctx: Context, project: Project) -> None:
        mint = project.mint_address
        if not mint:
            raise Skip("no mint address")
        if mint not in self._fetched:  # run for a single project without prepare
            self.prepare(ctx, [project])
        s = summarise(self._pairs.get(mint, []))
        source = URL.format(mints=mint)
        ctx.record(
            project,
            kind="check",
            category="market",
            key="market.dexscreener",
            value=evidence_value(s),
            source_url=source,
            collector=NAME,
        )
        snap = ctx.session.get(TokenSnapshot, (project.id, ctx.hour)) or TokenSnapshot(
            project_id=project.id, ts=ctx.hour
        )
        snap.source_url = source
        if s["pool_found"]:
            snap.price_usd = s["price_usd"]
            snap.liquidity_usd = s["liquidity_usd"]
            snap.volume_24h_usd = s["volume_24h_usd"]
            snap.fdv_usd = s["fdv_usd"]
        ctx.session.merge(snap)

        others = self._deployer_mints(ctx, project)
        if others:
            missing = [x for x in others if x not in self._fetched]
            if missing:
                for i in range(0, len(missing), BATCH):
                    batch = missing[i : i + BATCH]
                    payload = ctx.http.get(URL.format(mints=",".join(batch))).json()
                    for mint, pairs in pairs_by_mint(payload).items():
                        self._pairs.setdefault(mint, []).extend(pairs)
                    self._fetched.update(batch)
            info = {}
            for mint in sorted(others):
                o = summarise(self._pairs.get(mint, []))
                info[mint] = {
                    "pool_found": o["pool_found"],
                    "liquidity_usd": round_sig(o.get("liquidity_usd")),
                }
            ctx.record(
                project,
                kind="check",
                category="token",
                key="token.deployer_mints_market",
                value={"mints": info},
                source_url=cite_url(others),
                collector=NAME,
            )
