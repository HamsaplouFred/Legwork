"""Scraper review: the page shows what each search found and how posts were sorted, fixes replace
the AI's labels and become examples the sorter reads, and the local server refuses forged posts."""

import threading
import urllib.error
import urllib.request
from http.server import HTTPServer
from urllib.parse import urlencode

import pytest
from sqlalchemy import select

from collectors.ai.triage import system_blocks
from collectors.models import Post, Project
from collectors.review import Filters, apply_review, load, training_examples
from collectors.review_server import make_handler, render
from tests.test_x import NOW, _post, seeded  # noqa: F401 - fixture


def _umbra(session):
    return session.scalar(select(Project).where(Project.slug == "umbra"))


def test_page_shows_searches_picks_and_escapes_text(seeded):  # noqa: F811
    _post(seeded, 1, "<script>alert(1)</script> $ORBIT raise next week", "a",
          {"tickers": ["ORBIT"], "projects": []}, signal=True)  # fmt: skip
    small = Post(source="x", external_id="9", matched_by="feed:metadao", url="u", text="gm",
                 posted_at=NOW, author_handle="tiny", author_followers=3)  # fmt: skip
    seeded.add(small)
    seeded.commit()
    f = Filters()
    data = load(seeded, f)
    assert data["searches"]["Feed search: q"]["signals"] == 1
    assert data["searches"]["Feed search: metadao"]["sorted"] == 0
    html = render(data, f, "tok")
    assert "<script>alert" not in html and "&lt;script&gt;" in html
    assert "Goes to: Radar" in html and "Not sorted: small account" in html
    skipped = load(seeded, Filters(show="skipped"))["posts"]
    assert [p.external_id for p, *_ in skipped] == ["9"]


def test_fix_replaces_labels_keeps_what_ai_said_and_becomes_an_example(seeded):  # noqa: F811
    _post(seeded, 1, "Umbra budget vote passed", "a", {"tickers": [], "projects": ["Umbra"]})
    _post(seeded, 2, "gm", "b", {"tickers": [], "projects": []})
    seeded.commit()
    p1, p2 = seeded.scalars(select(Post).order_by(Post.external_id)).all()
    apply_review(seeded, p1.id, "fixed", topic="governance", signal=True, project_slug="umbra",
                 why="a passed proposal is news")  # fmt: skip
    apply_review(seeded, p1.id, "fixed", topic="governance", sentiment="positive")
    apply_review(seeded, p2.id, "right")
    assert (p1.topic, p1.signal, p1.project_id) == ("governance", True, _umbra(seeded).id)
    assert p1.review["was"]["topic"] == "upcoming_raise"  # the AI's answer survives a re-fix
    assert load(seeded, Filters())["right"] == 1
    examples = training_examples(seeded)
    assert examples == [
        {"post": "Umbra budget vote passed", "topic": "governance", "sentiment": "positive",
         "signal": True, "about_tracked_project": "Umbra", "editor_note": None}
    ]  # fmt: skip
    blocks = system_blocks(examples)
    assert "budget vote" in blocks[-1]["text"] and "cache_control" in blocks[-1]
    assert "cache_control" in system_blocks()[0]
    with pytest.raises(ValueError):
        apply_review(seeded, p2.id, "fixed", topic="moon")


def test_server_refuses_forged_posts(seeded, engine):  # noqa: F811
    _post(seeded, 1, "x", "a", {"tickers": [], "projects": []})
    seeded.commit()
    pid = seeded.scalar(select(Post.id))
    server = HTTPServer(("127.0.0.1", 0), make_handler(engine, "secret", 0))
    port = server.server_address[1]
    server.RequestHandlerClass = make_handler(engine, "secret", port)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    try:
        assert "Scraper review" in urllib.request.urlopen(base + "/").read().decode()

        def post(token):
            body = urlencode({"token": token, "id": pid, "verdict": "right", "back": "/"})
            return urllib.request.urlopen(base + "/review", data=body.encode())

        with pytest.raises(urllib.error.HTTPError) as err:
            post("wrong")
        assert err.value.code == 403
        assert post("secret").status == 200  # 303 followed back to the page
        seeded.expire_all()
        assert seeded.get(Post, pid).review["verdict"] == "right"
    finally:
        server.shutdown()


def test_runs_are_recorded_and_explained_in_plain_words(seeded, engine, monkeypatch):  # noqa: F811
    from datetime import UTC, datetime

    from collectors import cli, ops
    from collectors.runlog import next_social_run, plain, recent_runs

    monkeypatch.setattr("collectors.cli.make_engine", lambda: engine)
    busy = '/tweets/search: 503 {"error":"x_api_unavailable","message":"Xquik is busy"}'
    monkeypatch.setattr(ops, "social", lambda s: [f"x feeds: {busy}"])
    assert cli.main(["social"]) == 1

    def boom(s):
        raise RuntimeError("db gone")

    monkeypatch.setattr(ops, "hourly", boom)
    with pytest.raises(RuntimeError):
        cli.main(["hourly"])
    crashed, social = recent_runs(seeded)
    assert (social.job, social.ok, social.new_posts) == ("social", False, 0)
    assert "busy and turned the search away" in plain(social.problems[0])
    assert (crashed.job, crashed.ok) == ("hourly", False)
    assert crashed.problems == ["crashed: RuntimeError: db gone"]

    html = render(load(seeded, Filters()), Filters(), "tok")
    assert "Recent runs" in html and "busy and turned the search away" in html
    assert "crashed before finishing" in html

    at = datetime(2026, 12, 4, 20, 40, tzinfo=UTC)
    assert next_social_run(at) == datetime(2026, 12, 4, 21, 37, tzinfo=UTC)
    assert next_social_run(datetime(2026, 12, 4, 23, 50, tzinfo=UTC)).day == 5


def test_a_crash_is_never_explained_as_an_xquik_timeout():
    from collectors.runlog import plain

    msg = "crashed: InternalError: (psycopg.errors.IdleInTransactionSessionTimeout) terminating"
    assert "crashed before finishing" in plain(msg)
