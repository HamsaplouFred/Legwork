"""2e. Liveness: is the project's site up, and what does it link to?

For each project URL (website, app, docs): HTTP status, redirects, whether HTTPS worked with a valid
certificate, page title, placeholder detection, and the GitHub / app-store links on the page.
The GitHub and traction collectors read the links found here.
"""

from __future__ import annotations

import html as htmllib
import re
from typing import Any
from urllib.parse import urlparse

from collectors.http import blocked_host
from collectors.models import Project
from collectors.sources.base import Collector, Context, Skip

NAME = "liveness"

PLACEHOLDER_PHRASES = (
    "coming soon",
    "under construction",
    "domain is for sale",
    "this domain may be for sale",
    "buy this domain",
    "domain for sale",
    "parked free",
    "website is parked",
    "welcome to nginx",
    "it works!",
    "lorem ipsum",
    "default web site page",
    "account suspended",
)
PLACEHOLDER_MAX_TEXT = 1500
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
_TAG_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", re.I | re.S)
_GITHUB_RE = re.compile(
    r"https?://(?:www\.)?github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))(?:/([A-Za-z0-9._-]+))?",
    re.I,
)
_GITHUB_RESERVED = {
    "about",
    "features",
    "pricing",
    "sponsors",
    "login",
    "join",
    "topics",
    "marketplace",
    "enterprise",
    "collections",
    "settings",
    "orgs",
    "site",
    "security",
    "explore",
    "apps",
    "contact",
    "customer-stories",
    "readme",
    "trending",
    "notifications",
    "new",
}
_APPLE_RE = re.compile(r"https?://apps\.apple\.com/[^\s\"'<>]*?/id(\d+)", re.I)
_PLAY_RE = re.compile(r"https?://play\.google\.com/store/apps/details\?id=([A-Za-z0-9._]+)", re.I)


def visible_text(page: str) -> str:
    return re.sub(r"\s+", " ", htmllib.unescape(_TAG_RE.sub(" ", page))).strip()


def find_github_links(page: str) -> list[str]:
    """Return sorted unique "owner" or "owner/repo" strings linked from the page."""
    out: set[str] = set()
    for owner, repo in _GITHUB_RE.findall(page):
        if owner.lower() in _GITHUB_RESERVED:
            continue
        repo = (repo or "").removesuffix(".git")
        out.add(f"{owner}/{repo}" if repo and repo not in (".", "..") else owner)
    # drop a bare owner when we also have a specific repo under it
    owners_with_repo = {x.split("/")[0].lower() for x in out if "/" in x}
    return sorted(x for x in out if "/" in x or x.lower() not in owners_with_repo)


def find_app_links(page: str) -> dict[str, list[str]]:
    return {
        "apple": sorted(set(_APPLE_RE.findall(page))),
        "google": sorted(set(_PLAY_RE.findall(page))),
    }


def analyse(url: str, resp: Any) -> dict[str, Any]:
    """Turn one fetch result into the evidence value for product.site."""
    if resp.error:
        tls_problem = any(s in resp.error for s in ("SSL", "CERTIFICATE", "certificate"))
        return {
            "up": False,
            "status": None,
            "error": resp.error[:200],
            "tls_ok": False if tls_problem else None,
        }
    page = resp.text or ""
    m = _TITLE_RE.search(page)
    title = re.sub(r"\s+", " ", htmllib.unescape(m.group(1))).strip()[:200] if m else None
    text = visible_text(page)
    # Real sites say "feature X coming soon", so a phrase only counts when it's in the title or the
    # page has little else on it.
    haystack = f"{title or ''} {text}" if len(text) < PLACEHOLDER_MAX_TEXT else (title or "")
    match = next((p for p in PLACEHOLDER_PHRASES if p in haystack.lower()), None)
    final = resp.final_url or url
    return {
        "up": 200 <= resp.status < 400,
        "status": resp.status,
        "final_url": final,
        "redirected": urlparse(final).netloc != urlparse(url).netloc or bool(resp.redirects),
        "https": urlparse(final).scheme == "https",
        "tls_ok": True if urlparse(final).scheme == "https" else None,
        "title": title,
        "placeholder": match is not None,
        "placeholder_match": match,
        # A JS-rendered site can have little server-side text, so this is a hint, not a flag.
        "thin_page": len(text) < 200,
    }


class LivenessCollector(Collector):
    name = NAME

    def collect(self, ctx: Context, project: Project) -> None:
        urls = {
            "website": project.website_url,
            "app": project.app_url,
            "docs": project.docs_url,
        }
        # Never probe a site whose terms forbid automated access (e.g. Star's own token site).
        urls = {k: v for k, v in urls.items() if v and not blocked_host(v)}
        if not urls:
            raise Skip("no website, app or docs URL we may check automatically")
        for which, url in urls.items():
            resp = ctx.http.get(url, raise_errors=False)
            site = analyse(url, resp)
            ctx.record(
                project,
                kind="check",
                category="product",
                key=f"product.site:{which}",
                value=site,
                source_url=url,
                collector=NAME,
            )
            if not site["up"]:
                continue
            gh = find_github_links(resp.text)
            if gh:
                ctx.record(
                    project,
                    kind="check",
                    category="code",
                    key=f"code.github_links:{which}",
                    value={"links": gh},
                    source_url=url,
                    collector=NAME,
                )
            apps = find_app_links(resp.text)
            if apps["apple"] or apps["google"]:
                ctx.record(
                    project,
                    kind="check",
                    category="product",
                    key=f"product.app_links:{which}",
                    value=apps,
                    source_url=url,
                    collector=NAME,
                )
