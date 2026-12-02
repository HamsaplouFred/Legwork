"""2c. Onchain (Helius RPC): the mint account, labelled top holders, holder count, and the deployer.

- Mint: supply, decimals, mint/freeze authority, token program, Token-2022 extensions. The mint
  authority is labelled from `known_accounts`, and marked as a PDA (program-controlled) when it is
  off the ed25519 curve.
- Top 20 holders (`getTokenLargestAccounts`): each token account's owner is labelled from
  `known_accounts`, or as "program" when the owner is a PDA (pools, vaults, vesting contracts).
  `top10_pct_wallets_only` counts only unlabelled, on-curve owners.
- Helius-only (skipped on other RPCs): holder count via DAS `getTokenAccounts`, and the deployer
  (fee payer of the mint's first transaction, via `getTransactionsForAddress`) plus other mints it
  created in its first 100 transactions.
Docs: https://www.helius.dev/docs (checked 2 Dec 2026).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import select

from collectors.models import KnownAccount, Project, TokenSnapshot
from collectors.sources.base import Collector, Context, Skip, round_sig
from collectors.sources.solana import (
    TOKEN_2022_PROGRAM,
    TOKEN_PROGRAM,
    Rpc,
    explorer_url,
    is_on_curve,
    rpc_url,
)

NAME = "onchain"
HOLDER_PAGES_MAX = 10  # x 1000 accounts
DEPLOYER_TX_SCAN = 100


def known_labels(ctx: Context) -> dict[str, str]:
    return {a.address: a.label for a in ctx.session.scalars(select(KnownAccount)).all()}


def authority_info(address: str | None, labels: dict[str, str]) -> dict[str, Any]:
    if address is None:
        return {"address": None, "label": None, "is_pda": None}
    return {"address": address, "label": labels.get(address), "is_pda": not is_on_curve(address)}


def parse_mint(account: dict[str, Any] | None, labels: dict[str, str]) -> dict[str, Any]:
    if account is None:
        return {"exists": False}
    program = account.get("owner")
    info = account["data"]["parsed"]["info"]
    extensions = sorted(
        e.get("extension") for e in info.get("extensions") or [] if e.get("extension")
    )
    return {
        "exists": True,
        "program": {TOKEN_PROGRAM: "spl-token", TOKEN_2022_PROGRAM: "token-2022"}.get(
            program, program
        ),
        "supply": info["supply"],
        "decimals": info["decimals"],
        "mint_authority": authority_info(info.get("mintAuthority"), labels),
        "freeze_authority": authority_info(info.get("freezeAuthority"), labels),
        "extensions": extensions,
    }


def classify_holders(
    largest: list[dict[str, Any]],
    token_accounts: list[dict[str, Any] | None],
    supply_raw: str,
    labels: dict[str, str],
) -> dict[str, Any]:
    supply = Decimal(supply_raw)
    rows = []
    for entry, acct in zip(largest, token_accounts, strict=True):
        owner = None
        if acct is not None:
            owner = acct["data"]["parsed"]["info"].get("owner")
        label = labels.get(entry["address"]) or (labels.get(owner) if owner else None)
        if label is None and owner is not None and not is_on_curve(owner):
            label = "program"
        pct = float(Decimal(entry["amount"]) / supply * 100) if supply else 0.0
        rows.append(
            {
                "token_account": entry["address"],
                "owner": owner,
                "pct": round(pct, 2),
                "label": label,
            }
        )
    rows.sort(key=lambda r: r["pct"], reverse=True)
    wallets = [r for r in rows if r["label"] is None]
    return {
        "top": rows,
        "top10_pct_raw": round(sum(r["pct"] for r in rows[:10]), 1),
        "top10_pct_wallets_only": round(sum(r["pct"] for r in wallets[:10]), 1),
        "labelled_in_top20": sum(1 for r in rows if r["label"] not in (None, "program")),
        "program_owned_in_top20": sum(1 for r in rows if r["label"] == "program"),
    }


def tx_list(result: Any) -> list[dict[str, Any]]:
    """getTransactionsForAddress returns a list or an object wrapping one."""
    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        for k in ("data", "transactions", "items"):
            if isinstance(result.get(k), list):
                return result[k]
    return []


def fee_payer(tx: dict[str, Any]) -> str | None:
    keys = ((tx.get("transaction") or {}).get("message") or {}).get("accountKeys") or []
    if not keys:
        return None
    first = keys[0]
    return first.get("pubkey") if isinstance(first, dict) else first


def signature(tx: dict[str, Any]) -> str | None:
    sigs = (tx.get("transaction") or {}).get("signatures") or []
    return sigs[0] if sigs else tx.get("signature")


def minted_in(tx: dict[str, Any]) -> set[str]:
    """Mints created by InitializeMint/InitializeMint2 in a jsonParsed transaction."""
    instructions = list(
        ((tx.get("transaction") or {}).get("message") or {}).get("instructions") or []
    )
    for inner in (tx.get("meta") or {}).get("innerInstructions") or []:
        instructions.extend(inner.get("instructions") or [])
    out = set()
    for ix in instructions:
        parsed = ix.get("parsed")
        if isinstance(parsed, dict) and parsed.get("type") in ("initializeMint", "initializeMint2"):
            mint = (parsed.get("info") or {}).get("mint")
            if mint:
                out.add(mint)
    return out


class OnchainCollector(Collector):
    name = NAME

    def collect(self, ctx: Context, project: Project) -> None:
        if not project.mint_address:
            raise Skip("no mint address")
        url = rpc_url(ctx.settings)
        if not url:
            raise Skip("no HELIUS_API_KEY or SOLANA_RPC_URL configured")
        rpc = Rpc(ctx.http, url)
        mint = project.mint_address
        source = explorer_url(mint)
        labels = known_labels(ctx)

        mint_info = parse_mint(rpc.account_info(mint), labels)
        ctx.record(
            project,
            kind="check",
            category="token",
            key="token.mint",
            value=mint_info,
            source_url=source,
            collector=NAME,
        )
        if not mint_info["exists"]:
            return

        largest = rpc.largest_accounts(mint)
        accounts = rpc.multiple_accounts([e["address"] for e in largest])
        holders = classify_holders(largest, accounts, mint_info["supply"], labels)
        ctx.record(
            project,
            kind="check",
            category="token",
            key="token.top_holders",
            value=holders,
            source_url=f"{source}?tab=holders",
            collector=NAME,
        )
        snap = ctx.session.get(TokenSnapshot, (project.id, ctx.hour)) or TokenSnapshot(
            project_id=project.id, ts=ctx.hour, source_url=source
        )
        snap.top10_pct_raw = holders["top10_pct_raw"]
        snap.top10_pct_wallets_only = holders["top10_pct_wallets_only"]

        if rpc.helius:
            count, capped = self._holder_count(rpc, mint)
            snap.holder_count = count
            ctx.record(
                project,
                kind="check",
                category="market",
                key="market.holder_count",
                value={"value": round_sig(count), "at_least": capped},
                source_url=f"{source}?tab=holders",
                collector=NAME,
            )
            self._deployer(ctx, project, rpc)
        ctx.session.merge(snap)

    def _holder_count(self, rpc: Rpc, mint: str) -> tuple[int, bool]:
        owners: set[str] = set()
        for page in range(1, HOLDER_PAGES_MAX + 1):
            res = rpc.call(
                "getTokenAccounts",
                {"mint": mint, "page": page, "limit": 1000, "options": {"showZeroBalance": False}},
            )
            accounts = res.get("token_accounts") or []
            owners.update(a["owner"] for a in accounts if int(a.get("amount") or 0) > 0)
            if len(accounts) < 1000:
                return len(owners), False
        return len(owners), True

    def _deployer(self, ctx: Context, project: Project, rpc: Rpc) -> None:
        opts = {
            "transactionDetails": "full",
            "sortOrder": "asc",
            "encoding": "jsonParsed",
            "maxSupportedTransactionVersion": 0,
        }
        first = tx_list(
            rpc.call("getTransactionsForAddress", [project.mint_address, {**opts, "limit": 1}])
        )
        if not first:
            return
        deployer = fee_payer(first[0])
        if not deployer:
            return
        sig = signature(first[0])
        claimed = project.deployer_wallet
        ctx.record(
            project,
            kind="check",
            category="token",
            key="token.deployer",
            value={
                "address": deployer,
                "creation_signature": sig,
                "block_time": first[0].get("blockTime"),
                "claimed": claimed,
                "matches_claim": (deployer == claimed) if claimed else None,
            },
            source_url=f"https://explorer.solana.com/tx/{sig}" if sig else explorer_url(deployer),
            collector=NAME,
        )
        txs = tx_list(
            rpc.call("getTransactionsForAddress", [deployer, {**opts, "limit": DEPLOYER_TX_SCAN}])
        )
        mints: set[str] = set()
        for tx in txs:
            mints |= minted_in(tx)
        mints.discard(project.mint_address)
        ctx.record(
            project,
            kind="check",
            category="token",
            key="token.deployer_mints",
            value={
                "deployer": deployer,
                "other_mints": sorted(mints),
                "scanned_tx": len(txs),
                "capped": len(txs) >= DEPLOYER_TX_SCAN,
            },
            source_url=explorer_url(deployer),
            collector=NAME,
        )
