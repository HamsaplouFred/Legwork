"""2h. Traction: independent usage evidence.

- DefiLlama (free API, https://api-docs.defillama.com): TVL from GET /protocol/{slug} and revenue
  from GET /summary/fees/{slug}?dataType=dailyRevenue, for protocols that are listed. Slugs come
  from `seeds/editorial.yaml` and from defillama.com links in earlier traction evidence.
- Apple App Store: the public lookup API (https://itunes.apple.com/lookup?id=...) for app ids found
  on the project's own site or in traction sources. Google Play has no public API, so its links stay
  as product evidence only.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from collectors.editorial import editorial
from collectors.evidence import latest_values
from collectors.models import Project
from collectors.sources.base import Collector, Context, Skip, round_sig

NAME = "traction"
LLAMA = "https://api.llama.fi"
_LLAMA_LINK = re.compile(r"defillama\.com/protocol/([a-z0-9-]+)", re.I)
_APPLE_LINK = re.compile(r"apps\.apple\.com/\S*?/id(\d+)", re.I)


def parse_protocol(data: dict[str, Any]) -> dict[str, Any]:
    tvl = sorted(data.get("tvl") or [], key=lambda p: p["date"])
    if not tvl:
        return {"listed": True, "tvl_usd": None}
    latest = tvl[-1]
    month_ago = [p for p in tvl if p["date"] <= latest["date"] - 30 * 86400]
    change = None
    if month_ago and month_ago[-1]["totalLiquidityUSD"]:
        prev = month_ago[-1]["totalLiquidityUSD"]
        change = round((latest["totalLiquidityUSD"] - prev) / prev * 100)
    return {
        "listed": True,
        "name": data.get("name"),
        "category": data.get("category"),
        "chains": data.get("chains") or [],
        "tvl_usd": round_sig(latest["totalLiquidityUSD"]),
        "as_of": datetime.fromtimestamp(latest["date"], UTC).date().isoformat(),
        "change_30d_pct": change,
    }


def parse_revenue(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "listed": True,
        "revenue_24h_usd": round_sig(data.get("total24h")),
        "revenue_7d_usd": round_sig(data.get("total7d")),
        "revenue_all_time_usd": round_sig(data.get("totalAllTime")),
    }


def parse_apple(data: dict[str, Any]) -> dict[str, Any]:
    """The seller/developer name is deliberately dropped: for individual developers it's a personal
    name, and storing it could de-anonymise a pseudonymous founder (SPEC rule 2.4)."""
    results = data.get("results") or []
    if not results:
        return {"found": False}
    app = results[0]
    return {
        "found": True,
        "name": app.get("trackName"),
        "version": app.get("version"),
        "current_version_released": app.get("currentVersionReleaseDate"),
        "first_released": app.get("releaseDate"),
        "rating_count": round_sig(app.get("userRatingCount")),
        "url": app.get("trackViewUrl"),
    }


class TractionCollector(Collector):
    name = NAME

    def _slugs_and_apps(self, ctx: Context, project: Project) -> tuple[set[str], set[str]]:
        slugs = {e.slug for e in editorial().for_project("defillama", project.slug)}
        apps: set[str] = set()
        for value in latest_values(ctx.session, project.id, "traction.summary").values():
            for src in value.get("sources", []):
                slugs.update(m.lower() for m in _LLAMA_LINK.findall(src))
                apps.update(_APPLE_LINK.findall(src))
        for value in latest_values(ctx.session, project.id, "product.app_links:").values():
            apps.update(value.get("apple", []))
        return slugs, apps

    def collect(self, ctx: Context, project: Project) -> None:
        slugs, apps = self._slugs_and_apps(ctx, project)
        if not slugs and not apps:
            raise Skip("no DefiLlama listing or App Store app known")
        for slug in sorted(slugs):
            page = f"https://defillama.com/protocol/{slug}"
            resp = ctx.http.get(f"{LLAMA}/protocol/{slug}", raise_errors=False)
            if resp.status in (400, 404):
                value: dict[str, Any] = {"listed": False}
            elif resp.ok:
                value = parse_protocol(resp.json())
            else:
                raise RuntimeError(f"DefiLlama {slug}: HTTP {resp.status}")
            ctx.record(
                project,
                kind="check",
                category="traction",
                key=f"traction.defillama_tvl:{slug}",
                value=value,
                source_url=page,
                collector=NAME,
            )
            rev = ctx.http.get(
                f"{LLAMA}/summary/fees/{slug}?dataType=dailyRevenue", raise_errors=False
            )
            if rev.ok:
                ctx.record(
                    project,
                    kind="check",
                    category="traction",
                    key=f"traction.defillama_revenue:{slug}",
                    value=parse_revenue(rev.json()),
                    source_url=page,
                    collector=NAME,
                )
            elif rev.status in (400, 404):
                ctx.record(
                    project,
                    kind="check",
                    category="traction",
                    key=f"traction.defillama_revenue:{slug}",
                    value={"listed": False},
                    source_url=page,
                    collector=NAME,
                )
        for app_id in sorted(apps):
            resp = ctx.http.get(f"https://itunes.apple.com/lookup?id={app_id}")
            value = parse_apple(resp.json())
            ctx.record(
                project,
                kind="check",
                category="traction",
                key=f"traction.app_store:apple:{app_id}",
                value=value,
                source_url=value.get("url") or f"https://apps.apple.com/app/id{app_id}",
                collector=NAME,
            )
