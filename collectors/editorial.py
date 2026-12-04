"""Editor-approved facts from seeds/editorial.yaml (validated; every entry must have a source)."""

from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATH = ROOT / "seeds" / "editorial.yaml"


class _Entry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project: str
    source_url: HttpUrl


class KnownAccountEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    address: str = Field(min_length=32, max_length=44)
    label: Literal["pool", "treasury", "vesting", "multisig", "exchange"]
    project: str | None = None
    note: str | None = None
    source_url: HttpUrl


class DefiLlamaEntry(_Entry):
    slug: str


class TreasuryClaim(_Entry):
    as_of: date
    treasury_usd: float | None = None
    monthly_limit_usd: float | None = None
    runway_months: float | None = None


class Effect(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["budget_change", "buyback", "liquidation", "other"]
    from_usd: float | None = None
    to_usd: float | None = None


class ProposalEntry(_Entry):
    external_id: str
    title: str
    summary: str | None = None
    outcome: Literal["passed", "failed", "pending"] | None = None
    decided_at: date | None = None
    volume_usd: float | None = None
    traders: int | None = None
    effect: Effect | None = None


class IncidentEntry(_Entry):
    date: date
    title: str
    summary: str | None = None
    loss_usd: float | None = None
    users_affected: int | None = None
    resolution: Literal["unresolved", "reimbursed", "resolved"]


class FundingEntry(_Entry):
    date: date
    round: str
    amount_usd: float | None = None
    investors: list[str] = Field(default_factory=list)


class FounderCheck(_Entry):
    """An editor's check of something a project filed about a team member.
    confirmed: an independent record says it (press, registry, the code itself).
    repeated: another public page says it, but it traces back to the person (interview, own page).
    not_found: we searched and found no independent record. contradicted: a record says otherwise.
    source_url is the record that decided it; for not_found, the filing the claim came from."""

    person: str
    claim: str
    verdict: Literal["confirmed", "repeated", "not_found", "contradicted"]
    note: str
    checked_on: date


class Editorial(BaseModel):
    model_config = ConfigDict(extra="forbid")
    known_accounts: list[KnownAccountEntry] = Field(default_factory=list)
    defillama: list[DefiLlamaEntry] = Field(default_factory=list)
    treasury_claims: list[TreasuryClaim] = Field(default_factory=list)
    proposals: list[ProposalEntry] = Field(default_factory=list)
    incidents: list[IncidentEntry] = Field(default_factory=list)
    funding: list[FundingEntry] = Field(default_factory=list)
    founder_checks: list[FounderCheck] = Field(default_factory=list)

    def for_project(self, section: str, slug: str) -> list:
        return [e for e in getattr(self, section) if e.project == slug]


def read_editorial(path: Path | None = None) -> Editorial:
    raw = yaml.safe_load((path or DEFAULT_PATH).read_text()) or {}
    return Editorial.model_validate(raw)


@lru_cache
def editorial() -> Editorial:
    return read_editorial()
