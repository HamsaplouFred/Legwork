"""Shared collector plumbing.

A collector looks at one project at a time and writes evidence through `Context.record`.
The runner (`collectors/run.py`) gives each project its own savepoint, so one failure never
stops the run, and logs one line per project.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from collectors.config import Settings
from collectors.evidence import record_evidence
from collectors.http import Http
from collectors.models import Project


class Skip(Exception):
    """Raised when a collector has nothing to do for a project (logged as skipped)."""


@dataclass
class Context:
    session: Session
    http: Http
    settings: Settings
    now: datetime = field(default_factory=lambda: datetime.now(UTC))
    new_rows: int = 0

    @property
    def hour(self) -> datetime:
        """Snapshot timestamp: collectors running in the same hour share one snapshot row."""
        return self.now.replace(minute=0, second=0, microsecond=0)

    def record(
        self,
        project: Project,
        *,
        kind: str,
        category: str,
        key: str,
        value: dict[str, Any],
        source_url: str,
        collector: str,
        person_id: int | None = None,
        repo_id: int | None = None,
    ) -> int:
        row, created = record_evidence(
            self.session,
            project_id=project.id,
            kind=kind,
            category=category,
            key=key,
            value=value,
            source_url=source_url,
            fetched_at=self.now,
            collector=collector,
            person_id=person_id,
            repo_id=repo_id,
        )
        self.new_rows += int(created)
        return row.id


class Collector(ABC):
    name: str

    def prepare(self, ctx: Context, projects: list[Project]) -> None:  # noqa: B027
        """Optional once-per-run hook (e.g. batch API calls). Failures here fail every project."""

    @abstractmethod
    def collect(self, ctx: Context, project: Project) -> None:
        """Write evidence for one project. Raise Skip when there's nothing to check."""


def round_sig(x: float | None, sig: int = 2) -> float | None:
    """Round churny market figures for evidence rows (exact values live in snapshots), so an
    hourly run doesn't add a new evidence row for every tiny price move."""
    if x is None:
        return None
    if x == 0:
        return 0.0
    from math import floor, log10

    return float(round(x, -floor(log10(abs(x))) + (sig - 1)))
