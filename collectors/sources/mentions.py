"""Web mentions: articles in crypto news outlets' public RSS feeds and Hacker News stories that
name a project or one of its team by full name.

All sources are free and published for automated reading, so nothing here scrapes a site. RSS feeds
only carry their newest items, so the social job reads them every 3 hours and mentions build up
over time. A mention is recorded as a `claim` in `press` (what others say, not something we
verified), one row per article URL, so the same article found twice adds nothing.
"""

from __future__ import annotations

import hashlib
import html
import re
import xml.etree.ElementTree as ET  # expat >= 2.4 (bundled since Python 3.10) caps entity expansion
from collections.abc import Sequence
from typing import Any
from urllib.parse import quote, urlparse

from collectors.http import blocked_host
from collectors.models import Project
from collectors.sources.base import Collector, Context, Skip
from collectors.sources.x import looks_like_full_name, team

NAME = "mentions"
HN = "https://hn.algolia.com/api/v1/search_by_date"
PER_SOURCE = 10
FEEDS = (
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "https://cointelegraph.com/rss",
    "https://decrypt.co/feed",
    "https://blockworks.co/feed",
    "https://www.theblock.co/rss.xml",
    "https://www.dlnews.com/arc/outboundfeeds/rss/",
    "https://thedefiant.io/api/feed",
    "https://bitcoinmagazine.com/.rss/full/",
    "https://medium.com/feed/tag/solana",
    "https://medium.com/feed/tag/metadao",
    "https://medium.com/feed/tag/futarchy",
)
# a bare project name only counts next to one of these: names like "Volume" or "Final" are common
# words, and "solana" or "launch" sit next to them in half of all crypto headlines
LAUNCH_WORDS = ("metadao", "star.fun", "futarchy", "ico", "raise", "raises", "raised",
                "token sale", "presale", "tge", "oversubscribed")  # fmt: skip
# one-word names ("Final", "Star", "Spine") are too often plain words: they need one of these
LAUNCHPAD_WORDS = ("metadao", "futarchy", "star.fun", "ico")
# hosts many projects share: a link there says nothing about which project it is
SHARED_HOSTS = ("tiktok.com", "x.com", "twitter.com", "linktr.ee", "medium.com", "substack.com",
                "github.com", "github.io", "gitbook.io", "notion.site", "youtube.com", "t.me",
                "instagram.com", "vercel.app", "netlify.app", "star.fun", "metadao.fi")  # fmt: skip
_TAG_RE = re.compile(r"<[^>]+>")


def _domain(url: str | None) -> str | None:
    host = (urlparse(url or "").hostname or "").lower()
    return host.removeprefix("www.") or None


def own_site(project: Project) -> str | None:
    """The project's website host, unless it sits on a host many projects share."""
    site = _domain(project.website_url)
    shared = site and any(site == h or site.endswith("." + h) for h in SHARED_HOSTS)
    return None if shared else site


def team_terms(ctx: Context, project: Project) -> tuple[list[str], list[str]]:
    """(searchable full names, X and GitHub handles) of the project's named, non-anonymous team."""
    people = [p for p in team(ctx.session, project.id) if not p.is_anonymous]
    names = [p.display_name for p in people if looks_like_full_name(p.display_name)]
    handles = [f"@{p.x_handle}" for p in people if p.x_handle]
    handles += [f"github.com/{p.github_username}" for p in people if p.github_username]
    return names, [h.lower() for h in handles]


def parse_feed(text: str) -> list[dict[str, Any]]:
    """RSS items as {title, url, published, text}; text is the summary with tags stripped."""
    out = []
    for item in ET.fromstring(text.encode()).iter("item"):
        # Medium tags each feed's links (?source=rss----tag): one post, one URL
        link = (item.findtext("link") or "").strip().split("?source=rss")[0]
        if not link:
            continue
        summary = html.unescape(_TAG_RE.sub(" ", item.findtext("description") or ""))
        out.append(
            {
                "title": (item.findtext("title") or "").strip(),
                "url": link,
                "published": item.findtext("pubDate"),
                "text": " ".join(summary.split())[:1000],
            }
        )
    return out


def names_project(
    text: str, project: Project, names: Sequence[str], handles: Sequence[str] = ()
) -> str | None:
    """What in a piece of text ties it to this project, or None.

    Its website, @handle or $TICKER, or its name as written next to a raise word, each count on
    their own. A team member's full name ("team:<name>") counts only when the same text also names
    the project or one of the team's own handles: "Bill Lee" alone could be anyone called that."""
    lowered = text.lower()
    direct = _direct(text, lowered, project)
    project_named = re.search(rf"\b{re.escape(project.name.lower())}\b", lowered)
    if direct or project_named or any(h in lowered for h in handles):
        for n in names:
            if n.lower() in lowered:
                return f"team:{n}"
    return direct


def _direct(text: str, lowered: str, project: Project) -> str | None:
    site = own_site(project)
    if site and site in lowered:
        return "website"
    if project.x_handle and f"@{project.x_handle.lower()}" in lowered:
        return "x handle"
    ticker = project.ticker
    if ticker and len(ticker) >= 3 and re.search(rf"\${re.escape(ticker)}\b", text):
        return "ticker"
    named = re.search(rf"\b{re.escape(project.name)}\b", text)
    context = LAUNCH_WORDS if len(project.name.split()) > 1 else LAUNCHPAD_WORDS
    if named and any(re.search(rf"\b{re.escape(w)}\b", lowered) for w in context):
        return "name"
    return None


class SourceRefused(Exception):
    """A search API refused or failed, so "nothing found" would be a guess."""


def _hn(ctx: Context, project: Project) -> list[dict]:
    site = own_site(project)
    names, handles = team_terms(ctx, project)
    queries = [f"query={quote(project.name + ' solana')}"]
    # a founder's name only next to the project's, so stories about namesakes aren't even asked for
    queries += [f"query={quote(chr(34) + n + chr(34) + ' ' + project.name)}" for n in names]
    if site and not blocked_host(f"https://{site}"):
        queries.append(f"query={quote(site)}&restrictSearchableAttributes=url")
    out = []
    for q in queries:
        resp = ctx.http.get(f"{HN}?{q}&tags=story&hitsPerPage={PER_SOURCE}", raise_errors=False)
        data = resp.json() if resp.ok and resp.text.lstrip().startswith("{") else None
        if not isinstance(data, dict):
            raise SourceRefused(f"hackernews: {resp.status} {resp.error or resp.text[:80]}")
        for h in data.get("hits", []):
            link = h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}"
            # Algolia matches loosely: keep a story only if its title or link names the project
            seen = f"{h.get('title') or ''} {h.get('story_text') or ''} {link}"
            why = names_project(seen, project, names, handles) or (
                "website" if site and site in link else None
            )
            if not why:
                continue
            out.append(
                {
                    "source": "hackernews",
                    "title": h.get("title"),
                    "url": link,
                    "outlet": _domain(link),
                    "published": h.get("created_at"),
                    "discussion": f"https://news.ycombinator.com/item?id={h['objectID']}",
                    "matched_on": why,
                }
            )
    return out


class MentionsCollector(Collector):
    name = NAME
    sources: Sequence[str] = FEEDS
    search_hn = True

    def __init__(self) -> None:
        self.hn_down: str | None = None
        self.news: list[dict[str, Any]] = []
        self.feeds_down: list[str] = []

    def prepare(self, ctx: Context, projects: list[Project]) -> None:
        """Read every news feed once per run; each project is matched against all of them."""
        self.hn_down, self.news, self.feeds_down = None, [], []
        for url in FEEDS:
            resp = ctx.http.get(url, raise_errors=False, cache=False)
            try:
                if not resp.ok:
                    raise ValueError(f"HTTP {resp.status}")
                outlet = _domain(url)
                self.news += [{**i, "outlet": outlet} for i in parse_feed(resp.text)]
            except (ValueError, ET.ParseError) as exc:
                self.feeds_down.append(f"{_domain(url)}: {exc}"[:120])

    def collect(self, ctx: Context, project: Project) -> None:
        (names, handles), refused = team_terms(ctx, project), []
        found_list = []
        for i in self.news:
            why = names_project(f"{i['title']} {i['text']} {i['url']}", project, names, handles)
            if why:
                keep = ("title", "url", "outlet", "published", "updated")
                found_list.append(
                    {"source": "news", **{k: i.get(k) for k in keep}, "matched_on": why}
                )
        if len(self.feeds_down) == len(self.sources):
            refused.append("news feeds: all failed")
        if not self.search_hn:
            pass
        elif self.hn_down:
            refused.append(f"{self.hn_down} (refused earlier this run)")
        else:
            try:
                found_list += _hn(ctx, project)
            except SourceRefused as why:
                self.hn_down = str(why)  # stop asking it for the rest of the run
                refused.append(str(why))
        if len(refused) == (2 if self.search_hn else 1):
            raise SourceRefused("; ".join(refused))  # all down: an error, not "none found"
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
