"""Compute flags and v2 coverage scores for projects, and write them to `flags` / `coverage_scores`.

Flags are derived data, so each run replaces a project's flag rows. Coverage scores are appended
(one row per run) so changes over time stay visible.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from collectors.flags import metrics as m
from collectors.flags.rules import Outcome, Rule, evaluate
from collectors.flags.view import build_views
from collectors.models import CoverageScore, Flag, Project
from collectors.scoring.coverage import Card, score, sort_key

logger = logging.getLogger("collectors.flags")


@dataclass
class ProjectResult:
    slug: str
    card: Card
    flags: list[tuple[Rule, Outcome]]
    liquidity: float | None

    def count(self, color: str, triggered: bool | None) -> int:
        return sum(1 for r, o in self.flags if r.color == color and o.triggered is triggered)

    @property
    def red(self) -> int:
        return self.count("red", True)

    @property
    def sort_key(self) -> tuple:
        return sort_key(self.card.total, self.card.scores["traction"], self.red, self.liquidity)


def compute(
    session: Session, slugs: Sequence[str] | None = None, now: datetime | None = None
) -> list[ProjectResult]:
    """Evaluate, write, and return results sorted by the ranking rule."""
    now = now or datetime.now(UTC)
    q = select(Project).where(Project.status == "active").order_by(Project.slug)
    if slugs:
        q = q.where(Project.slug.in_(slugs))
    projects = session.scalars(q).all()
    by_slug = {p.slug: p for p in projects}
    results = []
    for view in build_views(session, list(projects), now):
        project = by_slug[view.slug]
        flags = evaluate(view)
        card = score(view)
        result = ProjectResult(view.slug, card, flags, m.liquidity(view).value)
        session.execute(delete(Flag).where(Flag.project_id == project.id))
        for rule, outcome in flags:
            session.add(
                Flag(
                    project_id=project.id,
                    rule_id=rule.id,
                    color=rule.color,
                    triggered=outcome.triggered,
                    detail=outcome.detail,
                    evidence_ids=sorted(set(outcome.evidence_ids)),
                    computed_at=now,
                )
            )
        counts = {
            "red": result.red,
            "green": result.count("green", True),
            "unknown": sum(1 for r, o in flags if o.triggered is None and r.color != "info"),
        }
        session.merge(
            CoverageScore(
                project_id=project.id,
                computed_at=now,
                scores_json=card.as_json(counts),
                total=card.total,
            )
        )
        results.append(result)
        logger.info(
            "scored", extra={"fields": {"project": view.slug, "total": card.total, **counts}}
        )
    session.flush()
    return sorted(results, key=lambda r: r.sort_key)


def ranking_table(results: list[ProjectResult]) -> str:
    lines = [" #  project              T B R M S  total  red green unk"]
    for i, r in enumerate(results, 1):
        s = r.card.scores
        unk = sum(1 for rule, o in r.flags if o.triggered is None and rule.color != "info")
        s = {k: "?" if v is None else v for k, v in s.items()}
        lines.append(
            f"{i:>2}  {r.slug:<20} {s['traction']:>1} {s['build']:>1} {s['runway']:>1} "
            f"{s['market']:>1} {s['safety']:>1}  {r.card.total:>5}  {r.red:>3} "
            f"{r.count('green', True):>5} {unk:>3}"
        )
    lines.append("? = unknown. Bars measure how much verifiable evidence exists, not quality.")
    return "\n".join(lines)
