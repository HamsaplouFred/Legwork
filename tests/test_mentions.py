"""Web mentions: GDELT + Hacker News, offline."""

from sqlalchemy import select

from collectors.models import Evidence
from collectors.run import run
from collectors.seed import load_seeds
from tests.conftest import SEEDS
from tests.fakes import FakeHttp


def test_mentions_recorded_filtered_and_deduped(session):
    load_seeds(session, SEEDS / "projects.yaml", SEEDS / "star_test_cases.yaml")
    session.commit()
    http = FakeHttp(unknown_get_status=404)
    art = "https://news.example.com/umbra-raise"
    http.route(
        "https://api.gdeltproject.org/",
        lambda url, _: (
            {
                "articles": [
                    {
                        "url": art,
                        "title": "Umbra raises",
                        "domain": "news.example.com",
                        "seendate": "20261201T000000Z",
                    }
                ]
            }
            if "Umbra" in url
            else {}
        ),
    )
    http.route(
        "https://hn.algolia.com/",
        lambda url, _: (
            {
                "hits": [
                    {
                        "objectID": "1",
                        "title": "Umbra on Solana",
                        "url": art,
                        "created_at": "2026-12-01T00:00:00Z",
                    },
                    {
                        "objectID": "2",
                        "title": "Unrelated story",
                        "url": "https://other.example.com",
                        "created_at": "2026-12-01T00:00:00Z",
                    },
                ]
            }
            if "umbra" in url.lower()
            else {"hits": []}
        ),
    )
    results = run(session, ["mentions"], ["umbra"], http=http)
    assert results["mentions"]["umbra"] == "ok:1"  # same URL from both sources is one row
    rows = session.scalars(select(Evidence).where(Evidence.collector == "mentions")).all()
    assert [(r.kind, r.category, r.source_url) for r in rows] == [("claim", "press", art)]
    assert run(session, ["mentions"], ["umbra"], http=http)["mentions"]["umbra"] == "ok:0"


def test_refused_source_is_never_reported_as_none_found(session):
    load_seeds(session, SEEDS / "projects.yaml", SEEDS / "star_test_cases.yaml")
    session.commit()
    http = FakeHttp()
    http.route("https://api.gdeltproject.org/", lambda url, _: "Please limit requests")
    status = run(session, ["mentions"], ["umbra"], http=http)["mentions"]["umbra"]
    assert status.startswith("skipped:no mentions found (not searched: gdelt")
    http.route("https://hn.algolia.com/", lambda url, _: "down")
    assert run(session, ["mentions"], ["umbra"], http=http)["mentions"]["umbra"].startswith("error")


def test_a_refusing_source_is_asked_once_per_run(session):
    load_seeds(session, SEEDS / "projects.yaml", SEEDS / "star_test_cases.yaml")
    session.commit()
    http = FakeHttp()
    http.route("https://api.gdeltproject.org/", lambda url, _: "Please limit requests")
    run(session, ["mentions"], ["umbra", "avici", "ripcars"], http=http)
    assert len([c for c in http.calls if "gdeltproject" in c]) == 1
