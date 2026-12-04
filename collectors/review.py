"""Checking the scraper's work: what each search found, how the AI sorted every post, and the
editor's corrections. A corrected post becomes a worked example the sorter reads on every later
run (collectors/ai/triage.py), and the correction itself replaces the AI's labels at once."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from collectors.ai.triage import MIN_ENGAGEMENT, MIN_FOLLOWERS, SENTIMENTS, TOPICS
from collectors.models import Post, Project
from collectors.runlog import next_social_run, recent_runs

TOPIC_LABEL = {
    "upcoming_raise": "Upcoming raise", "live_raise": "Live raise", "launch": "Launch",
    "product": "Product", "partnership": "Partnership", "funding": "Funding", "team": "Team",
    "token": "Token", "governance": "Governance", "security": "Security",
    "scam_claim": "Scam claim", "price_talk": "Price talk", "other": "Other",
}  # fmt: skip
EXAMPLES = 40  # most recent corrections the sorter is shown


def search_label(post: Post, project_name: str | None) -> str:
    """The search that found a post, in words."""
    how = post.matched_by
    if how == "project":
        return f"Posts about {project_name or 'a tracked project'}"
    if how == "feed:alpha-accounts":
        return "Accounts that keep posting alpha"
    if how.startswith("feed:"):
        return f"Feed search: {how[5:]}"
    return how


def engagement(post: Post) -> int:
    return sum(x or 0 for x in (post.likes, post.reposts, post.replies, post.quotes))


def status(post: Post) -> str:
    """sorted, waiting (will be sorted next run) or skipped (too little reach to pay for)."""
    if post.topic:
        return "sorted"
    reach = post.project_id is not None or (post.author_followers or 0) >= MIN_FOLLOWERS
    return "waiting" if reach or engagement(post) >= MIN_ENGAGEMENT else "skipped"


@dataclass(frozen=True)
class Filters:
    days: int = 3
    search: str = ""  # a search_label, or "" for all
    show: str = "all"  # all | unchecked | signals | fixed | skipped
    limit: int = 150


def load(session: Session, f: Filters, now: datetime | None = None) -> dict[str, Any]:
    """Everything the review page shows for the filters: per-search counts, the posts, accuracy."""
    now = now or datetime.now(UTC)
    rows = session.execute(
        select(Post, Project.name, Project.slug)
        .outerjoin(Project, Project.id == Post.project_id)
        .where(Post.fetched_at >= now - timedelta(days=f.days))
        .order_by(Post.posted_at.desc())
    ).all()
    searches: dict[str, dict[str, int]] = {}
    picked = []
    for post, name, slug in rows:
        label = search_label(post, name)
        s = searches.setdefault(label, {"found": 0, "sorted": 0, "signals": 0, "checked": 0})
        s["found"] += 1
        s["sorted"] += post.topic is not None
        s["signals"] += bool(post.signal)
        s["checked"] += post.review is not None
        if f.search and label != f.search:
            continue
        keep = {
            "all": True,
            "unchecked": post.topic is not None and post.review is None,
            "signals": bool(post.signal),
            "fixed": (post.review or {}).get("verdict") == "fixed",
            "skipped": status(post) == "skipped",
        }.get(f.show, True)
        if keep:
            picked.append((post, name, slug, label))
    reviews = session.scalars(select(Post.review).where(Post.review.is_not(None))).all()
    return {
        "searches": dict(sorted(searches.items(), key=lambda kv: -kv[1]["found"])),
        "posts": picked[: f.limit],
        "matching": len(picked),
        "total": len(rows),
        "runs": recent_runs(session),
        "next_social": next_social_run(now),
        "checked": len(reviews),
        "right": sum(1 for r in reviews if r.get("verdict") == "right"),
        "projects": session.execute(
            select(Project.id, Project.slug, Project.name).order_by(Project.name)
        ).all(),
    }


def apply_review(
    session: Session,
    post_id: int,
    verdict: str,
    *,
    topic: str | None = None,
    sentiment: str | None = None,
    signal: bool | None = None,
    project_slug: str | None = None,
    why: str = "",
    now: datetime | None = None,
) -> Post:
    """Record the editor's check. "fixed" replaces the AI's labels; what the AI said is kept in
    review["was"] (from the first check, so a second fix still shows the AI's own answer)."""
    post = session.get(Post, post_id)
    if post is None:
        raise ValueError(f"no post {post_id}")
    if verdict not in ("right", "fixed"):
        raise ValueError(f"unknown verdict {verdict!r}")
    if topic is not None and topic not in TOPICS:
        raise ValueError(f"unknown topic {topic!r}")
    if sentiment is not None and sentiment not in SENTIMENTS:
        raise ValueError(f"unknown sentiment {sentiment!r}")
    was = (post.review or {}).get("was") or {
        "topic": post.topic, "sentiment": post.sentiment, "signal": post.signal,
        "project_id": post.project_id, "model": post.sentiment_model,
    }  # fmt: skip
    if verdict == "fixed":
        if topic:
            post.topic = topic
        if sentiment:
            post.sentiment = sentiment
        if signal is not None:
            post.signal = signal
        if project_slug is not None:
            post.project_id = (
                session.scalar(select(Project.id).where(Project.slug == project_slug))
                if project_slug
                else None
            )
    post.review = {
        "verdict": verdict,
        "was": was,
        "why": why.strip()[:280],
        "at": (now or datetime.now(UTC)).isoformat(),
    }
    session.commit()
    return post


def training_examples(session: Session, limit: int = EXAMPLES) -> list[dict[str, Any]]:
    """The editor's most recent corrections, as worked examples for the sorter."""
    rows = session.execute(
        select(Post, Project.name)
        .outerjoin(Project, Project.id == Post.project_id)
        .where(Post.review.is_not(None))
        .order_by(Post.id.desc())
    ).all()
    out = []
    for post, name in rows:
        if (post.review or {}).get("verdict") != "fixed":
            continue
        out.append(
            {
                "post": post.text[:500],
                "topic": post.topic,
                "sentiment": post.sentiment,
                "signal": bool(post.signal),
                "about_tracked_project": name,
                "editor_note": (post.review or {}).get("why") or None,
            }
        )
        if len(out) >= limit:
            break
    return out
