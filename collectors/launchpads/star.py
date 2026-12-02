"""Star (star.fun) adapter.

Access method: Star's project pages load their data from GET https://star.fun/api/projects, which
is undocumented. Star's Terms of Use (section 21.1(i)) forbid bots and crawlers and robots.txt
disallows /api/, so live fetching is OFF: STAR_LIVE_FETCH=false, and star.fun is in
collectors.http.NO_AUTOMATION_HOSTS. Both change only with written permission from Star.

Confirmed field names (from the 2 Dec 2026 research pass): contract_address, developer_wallet,
github_project, is_verified, team_manual. Other field names (name, ticker, raise data) have not been
seen in a recorded response yet, so the parser accepts a few likely spellings and keeps the raw row
in `extra`. Replace the synthetic test fixture with a recorded response as soon as one is available.
"""

from __future__ import annotations

import re
from typing import Any

from collectors.config import get_settings
from collectors.launchpads.base import (
    JsonFetcher,
    LaunchpadAdapter,
    ListedProject,
    ListedRaise,
)

API_URL = "https://star.fun/api/projects"
PROJECT_URL = "https://star.fun/projects/{slug}"
_GITHUB_RE = re.compile(r"github\.com/([^/\s]+)(?:/([^/\s#?]+))?", re.I)


class LiveFetchDisabled(RuntimeError):
    pass


def _first(row: dict[str, Any], *keys: str) -> Any:
    for k in keys:
        v = row.get(k)
        if v not in (None, ""):
            return v
    return None


def star_slug(ticker: str, mint: str) -> str:
    """Star's URL pattern: <ticker>-<first 8 chars of mint>, lowercased."""
    return f"{ticker.lower()}-{mint[:8].lower()}"


def normalise_github(value: str | None) -> str | None:
    """Return "owner" or "owner/repo" from a URL or bare value."""
    if not value:
        return None
    m = _GITHUB_RE.search(value)
    if m:
        owner, repo = m.group(1), m.group(2)
        return f"{owner}/{repo.removesuffix('.git')}" if repo else owner
    return value.strip().strip("/") or None


def _team(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list):
        return []
    out = []
    for m in raw:
        if not isinstance(m, dict):
            continue
        name = _first(m, "display_name", "name")
        if not name:
            continue
        out.append(
            {
                "display_name": name,
                "role": _first(m, "role", "title") or "team",
                "x_handle": (_first(m, "x_handle", "twitter", "x") or "").lstrip("@") or None,
                "github_username": _first(m, "github_username", "github"),
            }
        )
    return out


def parse_projects(payload: Any) -> list[ListedProject]:
    rows = payload
    if isinstance(payload, dict):
        rows = _first(payload, "projects", "data", "items") or []
    if not isinstance(rows, list):
        raise ValueError("unexpected Star /api/projects shape")

    out: list[ListedProject] = []
    for row in rows:
        mint = _first(row, "contract_address")
        ticker = _first(row, "ticker", "symbol", "token_symbol")
        if not mint or not ticker:
            continue  # can't identify the token: skip rather than guess
        slug = _first(row, "slug") or star_slug(str(ticker), str(mint))
        verified = row.get("is_verified")
        out.append(
            ListedProject(
                launchpad="star",
                slug=slug,
                name=_first(row, "name", "project_name", "token_name"),
                ticker=str(ticker).upper(),
                mint_address=mint,
                launchpad_url=PROJECT_URL.format(slug=slug),
                source_url=API_URL,
                website_url=_first(row, "website", "website_url"),
                x_handle=(_first(row, "twitter", "x_handle", "x") or "").lstrip("@") or None,
                github=normalise_github(_first(row, "github_project")),
                deployer_wallet=_first(row, "developer_wallet"),
                launchpad_verified=bool(verified) if verified is not None else None,
                team=_team(row.get("team_manual")),
                extra={"raw": row},
            )
        )
    return out


class StarAdapter(LaunchpadAdapter):
    slug = "star"
    access_method = (
        "Undocumented JSON endpoint GET /api/projects; live fetch gated by STAR_LIVE_FETCH"
    )

    def __init__(self, fetch_json: JsonFetcher | None = None):
        self._fetch = fetch_json

    def _payload(self) -> Any:
        if self._fetch is None:
            if not get_settings().star_live_fetch:
                raise LiveFetchDisabled(
                    "Star live fetch is off (STAR_LIVE_FETCH=false). Confirm Star's terms first."
                )
            from collectors.http import HttpClient

            client = HttpClient()
            self._fetch = lambda url: client.get(url).json()
        return self._fetch(API_URL)

    def list_projects(self) -> list[ListedProject]:
        return parse_projects(self._payload())

    def list_raises(self) -> list[ListedRaise]:
        # Raise fields (cap, committed, window) haven't been seen in a recorded response yet.
        # Return nothing rather than guess field names; fill in once a response is recorded.
        return []

    def project_detail(self, key: str) -> ListedProject | None:
        """key = Star slug or mint address."""
        for p in self.list_projects():
            if key in (p.slug, p.mint_address):
                return p
        return None
