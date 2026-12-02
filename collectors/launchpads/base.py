"""Common interface every launchpad adapter implements.

Adapters only *read and normalise* what a launchpad publishes. Everything they return is what the
launchpad (or the project, through the launchpad) says: a claim until a collector checks it.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

JsonFetcher = Callable[[str], Any]


@dataclass(frozen=True)
class ListedProject:
    launchpad: str
    slug: str
    name: str | None
    ticker: str | None
    mint_address: str | None
    launchpad_url: str | None
    source_url: str
    website_url: str | None = None
    x_handle: str | None = None
    github: str | None = None
    deployer_wallet: str | None = None
    launchpad_verified: bool | None = None
    team: list[dict[str, Any]] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ListedRaise:
    launchpad: str
    project_slug: str
    status: str  # upcoming | live | closed | failed
    source_url: str
    cap_usd: float | None = None
    min_usd: float | None = None
    committed_usd: float | None = None
    participants: int | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None

    @property
    def oversubscription_x(self) -> float | None:
        if self.committed_usd is None or not self.cap_usd:
            return None
        return round(self.committed_usd / self.cap_usd, 2)


class LaunchpadAdapter(ABC):
    slug: str
    access_method: str  # one line, mirrored in README "Decisions"

    @abstractmethod
    def list_projects(self) -> list[ListedProject]: ...

    @abstractmethod
    def list_raises(self) -> list[ListedRaise]: ...

    @abstractmethod
    def project_detail(self, key: str) -> ListedProject | None: ...
