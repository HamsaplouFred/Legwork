"""A record of every scheduled job run, and its problems in plain words, for the review page."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.engine import Engine

from collectors.db import session_scope
from collectors.models import JobRun, Post

JOB_LABEL = {
    "social": "X scraper",
    "hourly": "Hourly: new projects and market data",
    "daily": "Daily: full research pass",
    "raises": "Live raises refresh",
}
SOCIAL_EVERY = timedelta(hours=3)
SOCIAL_MINUTE = 37  # .github/workflows/social.yml: "37 */3 * * *"
# (words in the raw message, what it means) - first match wins
PLAIN = (
    ("crashed", "The job crashed before finishing. Tell Claude and share this message."),
    ("insufficient_credits", "Xquik is out of credits. Top up at xquik.com; nothing was "
     "collected."),
    ("api_key_paused", "Xquik has paused the API key. Check your account at xquik.com."),
    ("unauthenticated", "Xquik rejected the API key. Check the XQUIK_API_KEY secret on GitHub."),
    ("x_api_unavailable", "Xquik was busy and turned the search away (their side, not ours). "
     "Nothing was collected; the next run tries again."),
    ("search_unavailable", "Xquik's search was down (their side). The next run tries again."),
    ("Timeout", "Xquik took too long to answer, so the search gave up. The next run tries again."),
    ("rate_limit_exceeded", "Asked Xquik too fast; it said slow down. Next run tries again."),
    ("triage", "Sorting posts with Claude failed, so new posts wait unsorted for the next run."),
)  # fmt: skip


def plain(problem: str) -> str:
    return next((words for key, words in PLAIN if key in problem), problem)


def record_run(
    engine: Engine, job: str, started: datetime, problems: list[str], crashed: str | None = None
) -> None:
    """Saved in its own session, so a run whose own session broke is still recorded."""
    with session_scope(engine) as s:
        new = None
        if job == "social":
            new = s.scalar(select(func.count()).select_from(Post).where(Post.fetched_at >= started))
        all_problems = [*problems, *([f"crashed: {crashed}"[:500]] if crashed else [])]
        s.add(
            JobRun(
                job=job[:16],
                started_at=started,
                finished_at=datetime.now(UTC),
                ok=not all_problems,
                new_posts=new,
                problems=[p[:500] for p in all_problems],
            )
        )


def recent_runs(session, limit: int = 15) -> list[JobRun]:
    return list(session.scalars(select(JobRun).order_by(JobRun.started_at.desc()).limit(limit)))


def next_social_run(now: datetime) -> datetime:
    """Next scheduled X scraper start (GitHub may start it a few minutes late)."""
    t = now.astimezone(UTC).replace(minute=SOCIAL_MINUTE, second=0, microsecond=0)
    t = t.replace(hour=t.hour - t.hour % 3)
    while t <= now:
        t += SOCIAL_EVERY
    return t
