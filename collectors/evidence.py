"""The single write path for `evidence` rows, shared by backfill and every collector.

A value is identified by (project_id, key, content_hash). Seeing the same value again only bumps
`last_checked_at`; a changed value adds a new row, so history is kept.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from collectors.models import EVIDENCE_CATEGORIES, EVIDENCE_KINDS, Evidence


def content_hash(value: dict[str, Any]) -> str:
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


def record_evidence(
    session: Session,
    *,
    project_id: int,
    kind: str,
    category: str,
    key: str,
    value: dict[str, Any],
    source_url: str,
    fetched_at: datetime,
    collector: str,
    person_id: int | None = None,
    repo_id: int | None = None,
) -> tuple[Evidence, bool]:
    """Insert or refresh one evidence row. Returns (row, created)."""
    if kind not in EVIDENCE_KINDS:
        raise ValueError(f"bad evidence kind {kind!r}")
    if category not in EVIDENCE_CATEGORIES:
        raise ValueError(f"bad evidence category {category!r}")
    if not source_url:
        raise ValueError(f"evidence {key!r} has no source_url")

    h = content_hash(value)
    row = session.scalar(
        select(Evidence).where(
            Evidence.project_id == project_id, Evidence.key == key, Evidence.content_hash == h
        )
    )
    if row is not None:
        if _aware(fetched_at) > _aware(row.last_checked_at):
            row.last_checked_at = fetched_at
        return row, False

    row = Evidence(
        project_id=project_id,
        person_id=person_id,
        repo_id=repo_id,
        kind=kind,
        category=category,
        key=key,
        value_json=value,
        source_url=source_url,
        fetched_at=fetched_at,
        last_checked_at=fetched_at,
        collector=collector,
        content_hash=h,
    )
    session.add(row)
    session.flush()
    return row, True


def _aware(dt: datetime) -> datetime:
    """SQLite drops tzinfo on read; treat naive values as UTC."""
    from datetime import UTC

    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def latest_values(session: Session, project_id: int, key_prefix: str) -> dict[str, dict[str, Any]]:
    """Most recently checked value for every key starting with `key_prefix`."""
    rows = session.scalars(
        select(Evidence)
        .where(Evidence.project_id == project_id, Evidence.key.startswith(key_prefix))
        .order_by(Evidence.last_checked_at, Evidence.id)
    ).all()
    out: dict[str, dict[str, Any]] = {}
    for r in rows:
        out[r.key] = r.value_json  # later rows overwrite earlier ones
    return out
