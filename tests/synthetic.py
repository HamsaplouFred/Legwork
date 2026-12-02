"""SYNTHETIC responses for sources that couldn't be recorded from the build machine on 2 Dec 2026:
- DexScreener (TLS failure), shape from the DexScreener OpenAPI spec (Pair object).
- getTokenLargestAccounts / getMultipleAccounts (public RPCs refuse it; needs Helius), shape from
  the Solana JSON-RPC docs.
- Helius DAS getTokenAccounts and getTransactionsForAddress (needs a key), shape from Helius docs.
Replace with recorded responses once a Helius key is set and DexScreener is reachable.
"""

from __future__ import annotations

from typing import Any

from tests.fakes import make_pda

COMPUTE_MINT = "4WtWLfKMMexVN5RkDAh88bs5rUx89GXuoDGnb7QVStar"
COMPUTE_SUPPLY = "999965726030857"  # from the recorded mint fixture
DEPLOYER = (
    "AmP7LzuR7nx7gkmi3Po9WQkomByLoQNzb6ojeTYQbxcB"  # Star's claimed deployer (on-curve wallet)
)
POOL_OWNER = make_pda("synthetic-pool-authority")
TREASURY = "3jvjfHrmPD7pNkxJib84utDwqoP7TxDduoKgQHwTsmuT"  # an on-curve key, labelled in tests
OTHER_MINT = make_pda("synthetic-other-mint")


def token_account(owner: str, mint: str = COMPUTE_MINT) -> dict[str, Any]:
    return {
        "data": {
            "parsed": {
                "info": {"owner": owner, "mint": mint, "tokenAmount": {}},
                "type": "account",
            },
            "program": "spl-token",
            "space": 165,
        },
        "executable": False,
        "lamports": 2039280,
        "owner": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
    }


def holders() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """(getTokenLargestAccounts value, getMultipleAccounts value).

    Holdings: pool 20%, wallet 20%, treasury 10%, then 17 wallets at 1% each."""
    supply = int(COMPUTE_SUPPLY)
    owners = [POOL_OWNER, DEPLOYER, TREASURY]
    shares = [0.20, 0.20, 0.10]
    # 17 small on-curve wallets: reuse real on-curve keys from the seed data
    wallets = [
        "2nPxoXkEDAY4FJAwxDUSGBu4wMj4nzP8Zz9feonGdSj7",
        "2g3o3rRZYe5ASYUHrryypQKKp86UECHRHxoE26Pwa8oj",
        "2SVsKbgVGMhh1uJgCMRvobmiZiqPrWpVqi3WLVHsV3qT",
    ]
    for i in range(17):
        owners.append(wallets[i % len(wallets)])
        shares.append(0.01)
    largest, accounts = [], []
    for i, (owner, share) in enumerate(zip(owners, shares, strict=True)):
        largest.append(
            {
                "address": make_pda(f"token-account-{i}"),
                "amount": str(int(supply * share)),
                "decimals": 6,
                "uiAmountString": str(supply * share / 1e6),
            }
        )
        accounts.append(token_account(owner))
    return largest, accounts


def dexscreener(mints_with_pools: dict[str, float]) -> Any:
    def handler(url: str, _body: Any) -> list[dict[str, Any]]:
        requested = url.rsplit("/", 1)[1].split(",")
        out = []
        for mint in requested:
            if mint in mints_with_pools:
                liq = mints_with_pools[mint]
                out.append(
                    {
                        "chainId": "solana",
                        "dexId": "meteora",
                        "url": f"https://dexscreener.com/solana/{mint[:8]}",
                        "pairAddress": f"pair-{mint[:8]}",
                        "labels": None,
                        "baseToken": {"address": mint, "name": "T", "symbol": "T"},
                        "quoteToken": {
                            "address": "So11111111111111111111111111111111111111112",
                            "name": "SOL",
                            "symbol": "SOL",
                        },
                        "priceNative": "0.001",
                        "priceUsd": "0.25",
                        "txns": {"h24": {"buys": 10, "sells": 5}},
                        "volume": {"h24": liq / 2},
                        "priceChange": {"h24": 1.5},
                        "liquidity": {"usd": liq, "base": 1, "quote": 1},
                        "fdv": liq * 10,
                        "marketCap": liq * 8,
                        "pairCreatedAt": 1785024000000,
                    }
                )
        return out

    return handler


def das_token_accounts() -> dict[str, Any]:
    return {
        "total": 3,
        "limit": 1000,
        "page": 1,
        "token_accounts": [
            {
                "address": make_pda("ta1"),
                "mint": COMPUTE_MINT,
                "owner": DEPLOYER,
                "amount": 5,
                "frozen": False,
            },
            {
                "address": make_pda("ta2"),
                "mint": COMPUTE_MINT,
                "owner": TREASURY,
                "amount": 7,
                "frozen": False,
            },
            {
                "address": make_pda("ta3"),
                "mint": COMPUTE_MINT,
                "owner": POOL_OWNER,
                "amount": 0,
                "frozen": False,
            },
        ],
    }


def tx(
    fee_payer: str,
    sig: str,
    instructions: list[dict[str, Any]],
    inner: list[dict[str, Any]] | None = None,
):
    return {
        "blockTime": 1784700000,
        "slot": 1,
        "transaction": {
            "signatures": [sig],
            "message": {
                "accountKeys": [{"pubkey": fee_payer, "signer": True, "writable": True}],
                "instructions": instructions,
            },
        },
        "meta": {"err": None, "innerInstructions": [{"index": 0, "instructions": inner or []}]},
    }


def init_mint(mint: str, kind: str = "initializeMint2") -> dict[str, Any]:
    return {
        "program": "spl-token",
        "programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
        "parsed": {"type": kind, "info": {"mint": mint, "decimals": 6}},
    }


def mint_history() -> list[dict[str, Any]]:
    return [tx(DEPLOYER, "SynthSigCreate", [init_mint(COMPUTE_MINT)])]


def deployer_history() -> dict[str, Any]:
    return {
        "data": [
            tx(DEPLOYER, "SynthSigCreate", [init_mint(COMPUTE_MINT)]),
            tx(DEPLOYER, "SynthSigOther", [], inner=[init_mint(OTHER_MINT, "initializeMint")]),
            tx(
                DEPLOYER,
                "SynthSigTransfer",
                [{"program": "system", "parsed": {"type": "transfer", "info": {}}}],
            ),
        ],
        "paginationToken": None,
    }
