"""2b. Founders: only people linked to the project through the seed data or the project's own pages,
and only through the GitHub username those sources published. No identity searching, ever.

For each such person: GitHub account age, their top non-fork repos, and whether they actually appear
among the contributors of the project's repos (read from the GitHub collector's evidence).
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select

from collectors.evidence import latest_values
from collectors.models import Person, Project, ProjectPerson
from collectors.sources.base import Collector, Context, Skip
from collectors.sources.github import API, GitHubRateLimited, gh_headers

NAME = "founders"


def parse_account(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "login": data["login"],
        "type": data.get("type"),
        "created_at": data.get("created_at"),
        "public_repos": data.get("public_repos"),
        # self-described on their GitHub profile: shown as what they say, not as checked history
        "name": data.get("name"),
        "company": data.get("company"),
        "bio": data.get("bio"),
        "blog": data.get("blog") or None,
        "location": data.get("location"),
        "followers": data.get("followers"),
    }


def top_repos(data: list[dict[str, Any]], n: int = 5) -> list[dict[str, Any]]:
    own = [r for r in data if not r.get("fork")]
    own.sort(key=lambda r: (r.get("stargazers_count") or 0, r.get("pushed_at") or ""), reverse=True)
    return [
        {
            "name": r["full_name"],
            "stars": r.get("stargazers_count") or 0,
            "created_at": r.get("created_at"),
            "pushed_at": r.get("pushed_at"),
        }
        for r in own[:n]
    ]


def commits_to_project(
    login: str, contributor_evidence: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    """contributor_evidence: {"code.contributors:owner/repo": value} for the project's repos."""
    if not contributor_evidence:
        return {"in_any": None, "repos": [], "checked_repos": 0}
    hits = []
    for key, value in sorted(contributor_evidence.items()):
        for c in value.get("top", []):
            if c["login"].lower() == login.lower():
                hits.append({"repo": key.split(":", 1)[1], "contributions": c["contributions"]})
    capped = any(v.get("capped") for v in contributor_evidence.values())
    # A miss in a capped (100+) contributor list is not proof of absence.
    in_any: bool | None = True if hits else (None if capped else False)
    return {"in_any": in_any, "repos": hits, "checked_repos": len(contributor_evidence)}


class FoundersCollector(Collector):
    name = NAME

    def collect(self, ctx: Context, project: Project) -> None:
        people = ctx.session.execute(
            select(Person, ProjectPerson)
            .join(ProjectPerson, ProjectPerson.person_id == Person.id)
            .where(ProjectPerson.project_id == project.id, Person.github_username.is_not(None))
        ).all()
        if not people:
            raise Skip("no team member with a published GitHub username")
        contributors = latest_values(ctx.session, project.id, "code.contributors:")
        headers = gh_headers(ctx.settings.github_token)
        for person, _link in people:
            login = person.github_username
            source = f"https://github.com/{login}"
            acct = ctx.http.get(f"{API}/users/{login}", headers=headers, raise_errors=False)
            if acct.status in (403, 429) and acct.headers.get("x-ratelimit-remaining") == "0":
                raise GitHubRateLimited("GitHub rate limit hit")
            if acct.status == 404:
                ctx.record(
                    project,
                    kind="check",
                    category="team",
                    key=f"team.github_account:{login}",
                    value={"exists": False},
                    source_url=source,
                    collector=NAME,
                    person_id=person.id,
                )
                continue
            if not acct.ok:
                raise RuntimeError(f"GitHub user {login}: HTTP {acct.status}")
            ctx.record(
                project,
                kind="check",
                category="team",
                key=f"team.github_account:{login}",
                value={"exists": True, **parse_account(acct.json())},
                source_url=source,
                collector=NAME,
                person_id=person.id,
            )

            repos = ctx.http.get(
                f"{API}/users/{login}/repos?per_page=100&sort=pushed&type=owner",
                headers=headers,
                raise_errors=False,
            )
            if repos.ok:
                ctx.record(
                    project,
                    kind="check",
                    category="team",
                    key=f"team.github_top_repos:{login}",
                    value={"repos": top_repos(repos.json())},
                    source_url=f"{source}?tab=repositories",
                    collector=NAME,
                    person_id=person.id,
                )

            ctx.record(
                project,
                kind="check",
                category="team",
                key=f"team.commits_to_project:{login}",
                value=commits_to_project(login, contributors),
                source_url=source,
                collector=NAME,
                person_id=person.id,
            )
