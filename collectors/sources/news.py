"""2i. Incidents and follow-on funding: editor-approved entries from `seeds/editorial.yaml` only,
each with a required source URL. Nothing here is scraped or inferred."""

from __future__ import annotations

import re

from collectors.editorial import editorial
from collectors.models import Project
from collectors.sources.base import Collector, Context, Skip

NAME = "news"


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


class NewsCollector(Collector):
    name = NAME

    def collect(self, ctx: Context, project: Project) -> None:
        incidents = editorial().for_project("incidents", project.slug)
        funding = editorial().for_project("funding", project.slug)
        if not incidents and not funding:
            raise Skip("no editor-approved incidents or funding")
        for i in incidents:
            ctx.record(
                project,
                kind="check",
                category="incident",
                key=f"incident:{i.date.isoformat()}:{_slug(i.title)}",
                value={
                    "date": i.date.isoformat(),
                    "title": i.title,
                    "summary": i.summary,
                    "loss_usd": i.loss_usd,
                    "users_affected": i.users_affected,
                    "resolution": i.resolution,
                },
                source_url=str(i.source_url),
                collector=NAME,
            )
        for f in funding:
            ctx.record(
                project,
                kind="check",
                category="traction",
                key=f"traction.follow_on_funding:{f.date.isoformat()}",
                value={
                    "date": f.date.isoformat(),
                    "round": f.round,
                    "amount_usd": f.amount_usd,
                    "investors": f.investors,
                },
                source_url=str(f.source_url),
                collector=NAME,
            )
