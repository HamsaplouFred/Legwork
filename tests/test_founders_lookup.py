"""Founder handle lookups accept only accounts that point back to the project."""

from collectors.models import Project
from collectors.sources.founders import activity, points_to

P = Project(
    name="Umbra", x_handle="UmbraPrivacy", website_url="https://www.umbra.cash",
    github_owner="umbra-defi",
)  # fmt: skip


def test_a_namesake_never_matches():
    assert points_to(P, "Building @UmbraPrivacy")
    assert points_to(P, None, "https://umbra.cash/team")
    assert points_to(P, "ex github.com/umbra-defi")
    assert not points_to(P, "Umbra fan, painter, dad")  # the name alone is not proof


def test_github_activity_summary():
    ev = [
        {"type": "PushEvent", "repo": {"name": "a/x"}, "created_at": "2026-12-01T00:00:00Z"},
        {"type": "PushEvent", "repo": {"name": "a/x"}, "created_at": "2026-12-03T00:00:00Z"},
        {"type": "WatchEvent", "repo": {"name": "b/y"}, "created_at": "2026-11-01T00:00:00Z"},
    ]
    out = activity(ev)
    assert out["events"] == 3 and out["last_active"] == "2026-12-03T00:00:00Z"
    assert out["by_type"] == {"PushEvent": 2, "WatchEvent": 1}
    assert out["repos"][0] == {"name": "a/x", "events": 2}
    assert activity([])["last_active"] is None
