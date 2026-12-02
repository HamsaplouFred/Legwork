"""Record real HTTP responses as test fixtures: python scripts/record_fixtures.py [group ...]

Each fixture is tests/fixtures/http/<group>/<name>.json holding the request and the raw response.
Tests serve them through tests/fakes.FakeHttp, so the test suite never touches the network.
Only unauthenticated, public endpoints are recorded; no API key ever ends up in a fixture.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from collectors.http import HttpClient  # noqa: E402
from collectors.sources.github import API, gh_headers  # noqa: E402

OUT = ROOT / "tests" / "fixtures" / "http"
RPC = "https://api.mainnet-beta.solana.com"
REPO = "anilyagiz/tdcc-exact-core"
COMPUTE_MINT = "4WtWLfKMMexVN5RkDAh88bs5rUx89GXuoDGnb7QVStar"
CARS_MINT = "CARSsxWPkpQWvfyRBwfGMGvysJBHdHGfE46X5MNgmeta"


def rpc(method: str, params: object) -> dict:
    return {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}


GET = {
    "github": [
        ("repo", f"{API}/repos/{REPO}", False),
        ("contributors", f"{API}/repos/{REPO}/contributors?per_page=100", False),
        ("commit_activity", f"{API}/repos/{REPO}/stats/commit_activity", False),
        (
            "commits_since",
            f"{API}/repos/{REPO}/commits?since=2026-07-22T00:00:00Z&per_page=1",
            False,
        ),
        ("releases", f"{API}/repos/{REPO}/releases?per_page=10", False),
        ("readme", f"{API}/repos/{REPO}/readme", True),
        (
            "owner_repos_umbra",
            f"{API}/users/umbra-defi/repos?per_page=100&sort=pushed&type=owner",
            False,
        ),
        (
            "owner_missing",
            f"{API}/users/this-owner-does-not-exist-receipts-test/repos?per_page=100&sort=pushed&type=owner",
            False,
        ),
        ("user_aaroncorkyj", f"{API}/users/AaronCorkyj", False),
        (
            "user_repos_aaroncorkyj",
            f"{API}/users/AaronCorkyj/repos?per_page=100&sort=pushed&type=owner",
            False,
        ),
    ],
    "liveness": [
        ("trace", "https://remindmetrace.com/", False),
        ("umbra", "https://www.umbraprivacy.com/", False),
        ("compute", "https://decentralizedcompute.company/", False),
    ],
    "defillama": [
        ("protocol_loyal", "https://api.llama.fi/protocol/loyal-earn", False),
        (
            "revenue_loyal",
            "https://api.llama.fi/summary/fees/loyal-earn?dataType=dailyRevenue",
            False,
        ),
        ("protocol_missing", "https://api.llama.fi/protocol/receipts-no-such-protocol", False),
    ],
    "dexscreener": [
        # CARS, UMBRA, LOYAL (MetaDAO); COMPUTE, PLAY, TRACE (Star)
        (
            "tokens_batch",
            "https://api.dexscreener.com/tokens/v1/solana/"
            "CARSsxWPkpQWvfyRBwfGMGvysJBHdHGfE46X5MNgmeta,PRVT6TB7uss3FrUd2D9xs2zqDBsa3GbMJMwCQsgmeta,"
            "4WtWLfKMMexVN5RkDAh88bs5rUx89GXuoDGnb7QVStar,PLaYu3PKhGqtmvuwp7GuyTY1PG6JkwgE7R45Zqystar,"
            "LYLikzBQtpa9ZgVrJsqYGQpR3cC1WMJrBHaXGrQmeta,TrcHfHQrfCczwT1qJGXNwuh9DYQGpB23zB8XBQ5Star",
            False,
        ),
    ],
    "apple": [
        ("lookup_trace", "https://itunes.apple.com/lookup?id=6789507729", False),
    ],
}
POST = {
    "rpc": [
        ("mint_compute", RPC, rpc("getAccountInfo", [COMPUTE_MINT, {"encoding": "jsonParsed"}])),
        ("mint_cars", RPC, rpc("getAccountInfo", [CARS_MINT, {"encoding": "jsonParsed"}])),
        # getTokenLargestAccounts is refused by every public RPC tried on 2 Dec 2026 (429 / "needs a
        # personal token"), so the holder fixtures are synthetic until a Helius key is available.
    ],
}


# Personal fields the collectors never use are removed before a fixture is written (SPEC rule 2.4).
PERSONAL_FIELDS = {
    "name", "company", "blog", "location", "email", "bio", "twitter_username", "hireable",
    "artistName", "sellerName", "artistViewUrl", "sellerUrl", "artistId",
}  # fmt: skip


def redact(text: str, url: str) -> str:
    if (
        not (url.startswith(f"{API}/users/") and url.count("/") == 4)
        and "itunes.apple.com" not in url
    ):
        return text
    data = json.loads(text)
    rows = data.get("results", []) if isinstance(data, dict) and "results" in data else [data]
    for row in rows:
        for f in PERSONAL_FIELDS:
            row.pop(f, None)
    return json.dumps(data)


def save(group: str, name: str, request: dict, resp) -> None:
    if resp.text and resp.status == 200:
        resp.text = redact(resp.text, request["url"])
    path = OUT / group / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    keep = {k: v for k, v in resp.headers.items() if k in ("link", "content-type")}
    path.write_text(
        json.dumps(
            {
                "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "request": request,
                "response": {
                    "status": resp.status,
                    "headers": keep,
                    "text": resp.text,
                    "final_url": resp.final_url,
                    "redirects": resp.redirects,
                    "error": resp.error,
                },
            },
            indent=1,
        )
    )
    print(f"{group}/{name}: {resp.status} {resp.error or ''}")


def main(groups: list[str]) -> None:
    """groups: e.g. ["github"]; or "github/commit_activity" to re-record one fixture."""
    http = HttpClient(cache_ttl=0)
    for group, items in GET.items():
        if groups and group not in groups and not any(g.startswith(group + "/") for g in groups):
            continue
        for name, url, raw in items:
            if groups and group not in groups and f"{group}/{name}" not in groups:
                continue
            headers = gh_headers(None, raw) if url.startswith(API) else None
            resp = http.get(url, headers=headers, raise_errors=False)
            for _ in range(4):  # GitHub stats: 202 while computing
                if resp.status != 202:
                    break
                time.sleep(3)
                resp = http.get(url, headers=headers, raise_errors=False)
            save(group, name, {"method": "GET", "url": url}, resp)
    for group, items in POST.items():
        if groups and group not in groups:
            continue
        for name, url, body in items:
            r = http.client.post(url, json=body)
            from collectors.http import Response

            resp = Response(url=url, status=r.status_code, text=r.text)
            save(group, name, {"method": "POST", "url": url, "body": body}, resp)
            time.sleep(1)


if __name__ == "__main__":
    main(sys.argv[1:])
