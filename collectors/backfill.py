"""Import the first research pass (seeds/evidence_2026-12-02.json) as evidence rows.

Mapping, per project (all rows use collector="backfill:<file name>"):
  liq / vol24 / valuation  -> evidence market.* (check), source = sources.market; token_snapshots
  holders (+ holders_asof) -> evidence market.holder_count (check), source = sources.holders
  raised                   -> raises row (closed) + evidence treasury.raised_usd (check)
  runway_mo                -> treasury_snapshots + evidence treasury.runway_months
                              (claim: company-reported on the launchpad page)
  traction + traction_src  -> evidence traction.summary, only when sources exist (claim when the
                              text says "company claim" or every source is the launchpad)
  code_detail + github     -> evidence code.summary (check), source = the GitHub URL, with repo
                              counts parsed from the note (parse_code_detail)
  safety_note              -> evidence token.authorities_note (check), source = explorer page,
                              with structured fields parsed from the note (parse_safety_note)
  scores / score           -> coverage_scores (scores_json.version = "v1-research-pass")
Not imported: `flags` and `team` free text (curator notes, already in the seed `notes`/`team`),
and anything without a source URL. Missing values stay missing (shown as Unknown), never guessed.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from collectors.evidence import record_evidence
from collectors.logs import log
from collectors.models import CoverageScore, Project, Raise, Repo, TokenSnapshot, TreasurySnapshot

logger = logging.getLogger(__name__)


class Scores(BaseModel):
    traction: int = Field(ge=0, le=2)
    code: int = Field(ge=0, le=2)
    runway: int = Field(ge=0, le=2)
    market: int = Field(ge=0, le=2)
    safety: int = Field(ge=0, le=2)


class Sources(BaseModel):
    market: str
    holders: str
    platform: str


class ResearchProject(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str
    name: str
    ticker: str
    platform: Literal["metadao", "star"]
    mint: str
    site: str
    x: str
    github: str | None = None
    raised: float | None = None
    valuation: float | None = None
    runway_mo: float | None = None
    liq: float | None = None
    vol24: float | None = None
    holders: int | None = None
    holders_asof: date | None = None
    traction: str
    traction_src: list[str]
    team: str
    flags: list[str]
    scores: Scores | None = None  # None: later passes leave scoring to v2
    score: int | None = None
    sources: Sources
    safety_note: str | None = None  # None: not checked, so no note is written
    checked: date
    code_detail: str | None = None


class ResearchFile(BaseModel):
    generated: date
    method: str
    onchain_source: str
    not_completed: list[str]
    screened_out: dict[str, Any]
    projects: list[ResearchProject]


LAUNCHPAD_HOSTS = ("metadao.fi", "star.fun")


def traction_kind(text: str, sources: list[str]) -> str:
    """A traction line is a CLAIM when it says so, or when every source is the launchpad itself
    (the launchpad repeating what the company told it). Otherwise it's a third-party check."""
    if "company claim" in text.lower():
        return "claim"
    hosts = [urlparse(s).hostname or "" for s in sources]
    if hosts and all(h.removeprefix("www.") in LAUNCHPAD_HOSTS for h in hosts):
        return "claim"
    return "check"


_WORD_NUMS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


def _num(word: str) -> int:
    return _WORD_NUMS.get(word.lower()) or int(word)


def parse_code_detail(text: str, checked: date | None = None) -> dict[str, Any]:
    """Structure the research pass's code note. Unrecognised wording stays None (Unknown).

    Patterns seen on 2 Dec 2026: "7 non-fork public repos", "One public repo", "only 2 public
    non-fork repos"; "1 pushed in last 30 days", "all 7 pushed in last 30 days",
    "none pushed since".
    """
    repos = re.search(
        r"\b(\d+|one|two|three|four|five) (?:non-fork public|public non-fork|public) repos?\b",
        text,
        re.I,
    )
    pushed = re.search(r"\b(?:all )?(\d+) pushed in last 30 days", text, re.I)
    pushed_30d: int | None = _num(pushed.group(1)) if pushed else None
    if pushed_30d is None and re.search(r"\bnone pushed since\b|\bno pushes since\b", text, re.I):
        pushed_30d = 0
    last = re.search(r"last push (\d{4}-\d{2}-\d{2})", text)
    # the most recent push is older than 30 days, so nothing moved in that window
    if (
        pushed_30d is None
        and last
        and checked
        and (checked - date.fromisoformat(last.group(1))).days > 30
    ):
        pushed_30d = 0
    return {
        "text": text,
        "non_fork_repos": _num(repos.group(1)) if repos else None,
        "pushed_30d": pushed_30d,
    }


def parse_safety_note(text: str, freeze_null_for_all: bool = False) -> dict[str, Any]:
    """Structure the research pass's token-authority note. Unrecognised wording stays None.

    freeze_null_for_all: the research file's `onchain_source` says the freeze authority was null
    for every mint it checked."""
    t = text.lower()
    freeze_off: bool | None = (
        True
        if ("freeze authority off" in t or "both revoked" in t or freeze_null_for_all)
        else None
    )
    mint: str | None = None
    label: str | None = None
    if "mint authority and freeze authority both revoked" in t:
        mint = "revoked"
    elif "mint authority" in t:
        mint = "present"
        if "treasury wallet" in t:
            label = "treasury"
        elif "multisig" in t:
            label = "multisig"
    return {
        "text": text,
        "freeze_authority_off": freeze_off,
        "mint_authority": mint,
        "mint_authority_label": label,
    }


def _at(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, tzinfo=UTC)


def read_research_file(path: Path) -> ResearchFile:
    data = ResearchFile.model_validate(json.loads(path.read_text()))
    for p in data.projects:
        if p.scores is not None and sum(p.scores.model_dump().values()) != p.score:
            raise ValueError(f"{p.slug}: score {p.score} != sum of category scores")
    return data


def backfill_project(
    session: Session, rp: ResearchProject, collector: str, freeze_null_for_all: bool = False
) -> int:
    """Returns the number of new evidence rows."""
    project = session.scalar(select(Project).where(Project.slug == rp.slug))
    if project is None:
        raise LookupError(f"project {rp.slug!r} not seeded; run `cli seed` first")
    if project.mint_address and project.mint_address != rp.mint:
        raise ValueError(f"{rp.slug}: mint differs between seed and research file")

    checked = _at(rp.checked)
    created = 0

    def ev(kind: str, category: str, key: str, value: dict[str, Any], src: str, at=checked):
        nonlocal created
        _, new = record_evidence(
            session,
            project_id=project.id,
            kind=kind,
            category=category,
            key=key,
            value=value,
            source_url=src,
            fetched_at=at,
            collector=collector,
        )
        created += int(new)

    src = rp.sources
    if rp.liq is not None:
        ev("check", "market", "market.liquidity_usd", {"value": rp.liq}, src.market)
    if rp.vol24 is not None:
        ev("check", "market", "market.volume_24h_usd", {"value": rp.vol24}, src.market)
    if rp.valuation is not None:
        ev("check", "market", "market.valuation_usd", {"value": rp.valuation}, src.market)
    if rp.holders is not None:
        holders_at = _at(rp.holders_asof) if rp.holders_asof else checked
        ev(
            "check",
            "market",
            "market.holder_count",
            {"value": rp.holders, "as_of": str(rp.holders_asof or rp.checked)},
            src.holders,
            holders_at,
        )
    if any(v is not None for v in (rp.liq, rp.vol24, rp.holders)):
        snap = session.get(TokenSnapshot, (project.id, checked)) or TokenSnapshot(
            project_id=project.id, ts=checked
        )
        snap.liquidity_usd = rp.liq
        snap.volume_24h_usd = rp.vol24
        snap.holder_count = rp.holders
        snap.source_url = src.market
        session.merge(snap)

    if rp.raised is not None:
        ev("check", "treasury", "treasury.raised_usd", {"value": rp.raised}, src.platform)
        r = session.scalar(
            select(Raise).where(Raise.project_id == project.id, Raise.source_url == src.platform)
        )
        if r is None:
            r = Raise(project_id=project.id, launchpad_id=project.launchpad_id)
            session.add(r)
        r.status = "closed"
        r.raised_usd = rp.raised
        r.source_url = src.platform
        r.fetched_at = checked

    if rp.runway_mo is not None:
        company_reported = rp.platform == "metadao"
        ev(
            "claim" if company_reported else "check",
            "treasury",
            "treasury.runway_months",
            {"value": rp.runway_mo, "company_reported": company_reported},
            src.platform,
        )
        snap_t = session.get(TreasurySnapshot, (project.id, checked)) or TreasurySnapshot(
            project_id=project.id, ts=checked
        )
        snap_t.runway_months = rp.runway_mo
        snap_t.runway_is_company_reported = company_reported
        snap_t.source_url = src.platform
        session.merge(snap_t)

    if rp.traction_src:
        ev(
            traction_kind(rp.traction, rp.traction_src),
            "traction",
            "traction.summary",
            # research_strength = the research pass's own 0-2 traction judgement (v1 scorecard),
            # kept so v2 scoring can reproduce it until live traction collectors add more.
            {
                "text": rp.traction,
                "sources": rp.traction_src,
                "research_strength": rp.scores.traction if rp.scores else None,
            },
            rp.traction_src[0],
        )

    if rp.github:
        owner, _, name = rp.github.partition("/")
        if name:
            repo_url = f"https://github.com/{owner}/{name}"
            if (
                session.scalar(
                    select(Repo).where(
                        Repo.project_id == project.id, Repo.owner == owner, Repo.name == name
                    )
                )
                is None
            ):
                session.add(
                    Repo(
                        project_id=project.id, owner=owner, name=name, url=repo_url, is_primary=True
                    )
                )
        else:
            repo_url = f"https://github.com/{owner}"
            project.github_owner = project.github_owner or owner
        if rp.code_detail:
            ev(
                "check",
                "code",
                "code.summary",
                parse_code_detail(rp.code_detail, rp.checked),
                repo_url,
            )

    if rp.safety_note is not None:
        ev(
            "check",
            "token",
            "token.authorities_note",
            parse_safety_note(rp.safety_note, freeze_null_for_all),
            f"https://explorer.solana.com/address/{rp.mint}",
        )

    if rp.scores is not None:
        scores = rp.scores.model_dump() | {"version": "v1-research-pass"}
        session.merge(
            CoverageScore(
                project_id=project.id, computed_at=checked, scores_json=scores, total=rp.score or 0
            )
        )
    session.flush()
    return created


def run_backfill(session: Session, path: Path) -> dict[str, int]:
    data = read_research_file(path)
    collector = f"backfill:{path.name}"
    freeze_null_for_all = "freeze authority was null for all" in data.onchain_source.lower()
    results: dict[str, int] = {}
    for rp in data.projects:
        try:
            with session.begin_nested():
                results[rp.slug] = backfill_project(session, rp, collector, freeze_null_for_all)
            log(logger, "backfilled project", project=rp.slug, new_evidence=results[rp.slug])
        except Exception as exc:  # one bad project never stops the run
            logger.error(
                "backfill failed", extra={"fields": {"project": rp.slug, "error": str(exc)}}
            )
            results[rp.slug] = -1
    return results
