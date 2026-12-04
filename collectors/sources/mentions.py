"""Web mentions: news articles (GDELT) and Hacker News stories that name a project.

Both sources are public APIs meant for automated use, so nothing here scrapes a site. A mention is
recorded as a `claim` in `press` (what others say, not something we verified), one row per article
URL, so the same article found twice adds nothing.
"""

from __future__ import annotations

import hashlib
import time
from urllib.parse import quote, urlparse

from collectors.http import blocked_host
from collectors.models import Project
from collectors.sources.base import Collector, Context, Skip

NAME = "mentions"
GDELT = "https://api.gdeltproject.org/api/v2/doc/doc"
HN = "https://hn.algolia.com/api/v1/search_by_date"
GDELT_GAP_S = 5.0  # GDELT asks for at most one request every 5 seconds
PER_SOURCE = 10
_last_gdelt = 0.0


def _domain(url: str | None) -> str | None:
    host = (urlparse(url or "").hostname or "").lower()
    return host.removeprefix("www.") or None


class SourceRefused(Exception):
    """A search API refused or failed, so "nothing found" would be a guess."""


def _gdelt(ctx: Context, project: Project) -> list[dict]:
    global _last_gdelt
    wait = GDELT_GAP_S - (time.monotonic() - _last_gdelt)
    if wait > 0:
        time.sleep(wait)
    q = quote(f'"{project.name}" solana')
    params = f"mode=artlist&format=json&sort=datedesc&timespan=3months&maxrecords={PER_SOURCE}"
    resp = ctx.http.get(f"{GDELT}?query={q}&{params}", raise_errors=False)
    _last_gdelt = time.monotonic()
    if not resp.ok or not resp.text.lstrip().startswith("{"):
        # GDELT answers errors and "slow down" as plain text
        raise SourceRefused(f"gdelt: {resp.status} {resp.error or resp.text[:80]}")
    return [
        {
            "source": "gdelt",
            "title": a.get("title"),
            "url": a["url"],
            "outlet": a.get("domain"),
            "published": a.get("seendate"),
        }
        for a in resp.json().get("articles", [])
        if a.get("url")
    ]


def _hn(ctx: Context, project: Project) -> list[dict]:
    site = _domain(project.website_url)
    queries = [f"query={quote(project.name + ' solana')}"]
    if site and not blocked_host(f"https://{site}"):
        queries.append(f"query={quote(site)}&restrictSearchableAttributes=url")
    name, out = project.name.lower(), []
    for q in queries:
        resp = ctx.http.get(f"{HN}?{q}&tags=story&hitsPerPage={PER_SOURCE}", raise_errors=False)
        if not resp.ok:
            raise SourceRefused(f"hackernews: {resp.status} {resp.error or ''}")
        for h in resp.json().get("hits", []):
            link = h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}"
            # Algolia matches loosely: keep a story only if its title or link names the project
            if name not in (h.get("title") or "").lower() and (not site or site not in link):
                continue
            out.append(
                {
                    "source": "hackernews",
                    "title": h.get("title"),
                    "url": link,
                    "outlet": _domain(link),
                    "published": h.get("created_at"),
                    "discussion": f"https://news.ycombinator.com/item?id={h['objectID']}",
                }
            )
    return out


class MentionsCollector(Collector):
    name = NAME

    def __init__(self) -> None:
        self.down: set[str] = set()

    def prepare(self, ctx: Context, projects: list[Project]) -> None:
        # once a source refuses (slow retries, rate limit), stop asking it for the rest of the run
        self.down = set()

    def collect(self, ctx: Context, project: Project) -> None:
        found_list, refused = [], []
        for search in (_gdelt, _hn):
            if search.__name__ in self.down:
                refused.append(f"{search.__name__[1:]}: refused earlier this run")
                continue
            try:
                found_list += search(ctx, project)
            except SourceRefused as why:
                self.down.add(search.__name__)
                refused.append(str(why))
        if len(refused) == 2:
            raise SourceRefused("; ".join(refused))  # both down: an error, not "none found"
        found = {m["url"]: m for m in reversed(found_list)}
        if not found:
            raise Skip("no mentions found" + (f" (not searched: {refused[0]})" if refused else ""))
        for m in found.values():
            ctx.record(
                project,
                kind="claim",
                category="press",
                key=f"press.mention:{hashlib.sha1(m['url'].encode()).hexdigest()[:16]}",
                value=m,
                source_url=m["url"],
                collector=NAME,
            )
