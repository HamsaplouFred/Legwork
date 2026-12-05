"""Back history for web mentions: news outlets' own sitemaps, which list every article they have
published with its date (and, in news sitemaps, its headline).

Sitemaps exist so that machines read them; robots.txt is obeyed for every sitemap file. Only
links and headlines are read, never the articles, so a founder named only in an article's body is
not found. Run once (or now and then) with `python -m collectors.cli run mentions-archive --all`;
the 3-hourly RSS pass keeps it current after that.
"""

from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET  # expat >= 2.4 (bundled since Python 3.10) caps entity expansion
from collections.abc import Iterator
from datetime import date
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

from collectors.http import USER_AGENT, Http
from collectors.models import Project
from collectors.sources.base import Context
from collectors.sources.mentions import MentionsCollector

NAME = "mentions-archive"
SITEMAPS = (
    "https://cointelegraph.com/sitemap.xml",
    "https://blockworks.co/sitemap.xml",
    "https://www.dlnews.com/arc/outboundfeeds/sitemap-archive-index/",
    "https://decrypt.co/sitemap_index.xml",
    "https://www.theblock.co/sitemap_tbco_index.xml",
    "https://thedefiant.io/sitemap/index.xml",
)  # CoinDesk's sitemaps sit behind a bot checkpoint (HTTP 429); its RSS feed still works
SINCE = date(2025, 1, 1)  # MetaDAO's permissionless raises start in 2025
MAX_FILES = 300  # sitemap files read per site
GAP_S = 0.5  # between requests to the same site
# sitemaps of things that aren't articles
SKIP = (
    "categor", "tag", "author", "page", "podcast", "price", "event", "video", "image", "predict",
    "stories", "rollup",
    "/es/", "/fr/", "/de/", "/it/", "/pt/", "/jp/", "/ko/", "/tr/", "/ar/", "/zh/", "/ru/", "/uk/",
)  # fmt: skip
_YEAR_MONTH = re.compile(r"(20\d\d)[-/_](1[0-2]|0?[1-9])(?!\d)")  # 2025-03, 2013-8


def _tag(el: ET.Element) -> str:
    return el.tag.rsplit("}", 1)[-1]


def _child(el: ET.Element, name: str) -> str | None:
    for c in el.iter():
        if _tag(c) == name and c.text:
            return c.text.strip()
    return None


def _news_title(el: ET.Element) -> str | None:
    """The headline from a Google News sitemap entry; image captions also use <title>."""
    for c in el.iter():
        if _tag(c) == "title" and "sitemap-news" in c.tag and c.text:
            return c.text.strip()
    return None


def too_old(loc: str, lastmod: str | None, since: date) -> bool:
    """A sitemap file is skipped when its lastmod, or a year-month in its name, is before since."""
    if lastmod and lastmod[:10] < since.isoformat():
        return True
    m = _YEAR_MONTH.search(urlparse(loc).path)
    return bool(m) and (int(m.group(1)), int(m.group(2))) < (since.year, since.month)


def slug_title(url: str) -> str:
    slug = urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]
    slug = re.sub(r"\.html?$|-[0-9a-f]{8,}$|^\d+-", "", slug)
    return " ".join(w.capitalize() for w in slug.split("-") if w)


def parse_sitemap(text: str) -> tuple[list[tuple[str, str | None]], list[dict[str, Any]]]:
    """(child sitemaps as (loc, lastmod), articles as {url, title, published})."""
    root = ET.fromstring(text.encode())
    children, articles = [], []
    for el in root:
        loc = _child(el, "loc")
        if not loc:
            continue
        if _tag(el) == "sitemap":
            children.append((loc, _child(el, "lastmod")))
        elif _tag(el) == "url":
            articles.append(
                {
                    "url": loc,
                    "title": _news_title(el) or slug_title(loc),
                    # lastmod is often the last edit, not the publish date: kept apart
                    "published": _child(el, "publication_date"),
                    "updated": _child(el, "lastmod"),
                }
            )
    return children, articles


def walk(http: Http, root: str, since: date) -> Iterator[dict[str, Any]]:
    """Every article a site's sitemaps list since `since`, newest files first as listed."""
    robots = RobotFileParser()
    resp = http.get(urljoin(root, "/robots.txt"), raise_errors=False)
    robots.parse(resp.text.splitlines() if resp.ok else [])
    queue, seen = [root], set()
    while queue and len(seen) < MAX_FILES:
        loc = queue.pop(0)
        if loc in seen or not robots.can_fetch(USER_AGENT, loc):
            continue
        seen.add(loc)
        time.sleep(GAP_S)
        resp = http.get(loc, raise_errors=False, cache=False)
        if not resp.ok:
            continue
        try:
            children, articles = parse_sitemap(resp.text)
        except ET.ParseError:
            continue
        queue += [
            c for c, lastmod in children
            if not too_old(c, lastmod, since) and not any(s in c.lower() for s in SKIP)
        ]  # fmt: skip
        for a in articles:
            when = a["published"] or a["updated"]
            if not when or when[:10] >= since.isoformat():
                yield a


class MentionsArchiveCollector(MentionsCollector):
    """The mentions collector, fed from sitemaps instead of RSS, without Hacker News (whose
    search already covers all of history in the regular pass)."""

    name = NAME
    sources = SITEMAPS
    search_hn = False

    def prepare(self, ctx: Context, projects: list[Project]) -> None:
        self.hn_down, self.news, self.feeds_down = None, [], []
        ctx.session.commit()  # the walk takes minutes, and Neon kills idle transactions
        for root in SITEMAPS:
            outlet = (urlparse(root).hostname or "").removeprefix("www.")
            found = [{**a, "text": "", "outlet": outlet} for a in walk(ctx.http, root, SINCE)]
            if not found:
                self.feeds_down.append(f"{outlet}: no articles read")
            self.news += found
