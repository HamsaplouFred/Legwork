"""Web mentions: news RSS feeds + Hacker News, offline."""

from sqlalchemy import select

from collectors.models import Evidence, Project
from collectors.run import run
from collectors.seed import load_seeds
from collectors.sources.mentions import FEEDS, names_project, parse_feed
from tests.conftest import SEEDS
from tests.fakes import FakeHttp

ART = "https://news.example.com/umbra-raise"
RSS = f"""<rss><channel>
<item><title>Umbra opens its MetaDAO raise</title><link>{ART}</link>
<description>&lt;p&gt;The privacy app &lt;b&gt;launches&lt;/b&gt; on Solana&lt;/p&gt;</description>
<pubDate>Tue, 01 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>Bitcoin trading volume falls</title><link>https://news.example.com/btc</link></item>
</channel></rss>"""


def _seeded(session):
    load_seeds(session, SEEDS / "projects.yaml", SEEDS / "star_test_cases.yaml")
    session.commit()


def _hn(url, _):
    hits = [
        {"objectID": "1", "title": "Umbra on Solana", "url": ART, "created_at": "2026-12-01"},
        {"objectID": "2", "title": "Unrelated", "url": "https://o.example", "created_at": "x"},
    ]
    return {"hits": hits if "umbra" in url.lower() else []}


def test_mentions_recorded_filtered_and_deduped(session):
    _seeded(session)
    http = FakeHttp(unknown_get_status=404)
    http.add_get(FEEDS[0], 200, RSS)
    http.route("https://hn.algolia.com/", _hn)
    results = run(session, ["mentions"], ["umbra"], http=http)
    assert results["mentions"]["umbra"] == "ok:1"  # same URL from both sources is one row
    rows = session.scalars(select(Evidence).where(Evidence.collector == "mentions")).all()
    assert [(r.kind, r.category, r.source_url) for r in rows] == [("claim", "press", ART)]
    assert rows[0].value_json["outlet"] == "coindesk.com"
    assert run(session, ["mentions"], ["umbra"], http=http)["mentions"]["umbra"] == "ok:0"


def test_feeds_parse_and_strip_html():
    items = parse_feed(RSS)
    assert [i["url"] for i in items] == [ART, "https://news.example.com/btc"]
    assert items[0]["text"] == "The privacy app launches on Solana"
    medium = "<rss><channel><item><link>https://medium.com/@a/p-1?source=rss----x-5</link></item>"
    assert parse_feed(medium + "</channel></rss>")[0]["url"] == "https://medium.com/@a/p-1"


def test_a_bare_name_needs_a_launch_word_and_a_team_name_is_enough():
    p = Project(name="Volume", ticker="VOL", website_url="https://volumelaw.app")
    assert not names_project("Bitcoin trading Volume hits a record", p, [])
    assert not names_project("trading volume on solana", p, [])  # lower-case: the common word
    assert names_project("Volume opens its raise on MetaDAO", p, []) == "name"
    ada = ["Ada Lovelace"]
    # a founder's name alone could be a namesake: it needs the project or their handle with it
    assert not names_project("Ada Lovelace joins a16z", p, ada)
    assert names_project("Ada Lovelace's Volume ships v2", p, ada) == "team:Ada Lovelace"
    assert names_project("Ada Lovelace (@ada_builds) joins", p, ada, ["@ada_builds"]) == (
        "team:Ada Lovelace"
    )
    assert not names_project("Solana Schedules Final Cut", Project(name="Final"), [])
    assert not names_project("Star Atlas Announces Launch", Project(name="Star"), [])
    final = Project(name="Final")
    assert not names_project("Dtx Exchange Sets Final Token Price As Presale Concludes", final, [])
    assert names_project("Final opens its ICO on Star", final, []) == "name"
    assert names_project("Laso Finance next to raise", Project(name="Laso Finance"), []) == "name"
    tiktok = Project(name="Skiller AI", website_url="https://www.tiktok.com/@skiller")
    assert not names_project("a video on tiktok.com", tiktok, [])  # a shared host is no proof
    assert names_project("see volumelaw.app", p, []) and names_project("buy $VOL now", p, [])


def test_refused_source_is_never_reported_as_none_found(session):
    _seeded(session)
    http = FakeHttp()
    http.route("https://hn.algolia.com/", lambda url, _: "down")
    status = run(session, ["mentions"], ["umbra"], http=http)["mentions"]["umbra"]
    assert status.startswith("skipped:no mentions found (not searched: hackernews")
    for feed in FEEDS:
        http.add_get(feed, 503, "")
    assert run(session, ["mentions"], ["umbra"], http=http)["mentions"]["umbra"].startswith("error")


def test_feeds_are_read_once_per_run_and_a_refusing_hn_is_asked_once(session):
    _seeded(session)
    http = FakeHttp()
    http.route("https://hn.algolia.com/", lambda url, _: "down")
    run(session, ["mentions"], ["umbra", "avici", "ripcars"], http=http)
    assert len([c for c in http.calls if "hn.algolia" in c]) == 1
    assert len([c for c in http.calls if FEEDS[0] in c]) == 1


def test_archive_reads_sitemaps_since_2025_and_records_matches(session, monkeypatch):
    from collectors.sources import archive

    monkeypatch.setattr(archive, "GAP_S", 0.0)
    monkeypatch.setattr(archive, "SITEMAPS", ("https://news.example/sitemap.xml",))
    _seeded(session)
    http = FakeHttp(unknown_get_status=404)
    http.add_get("https://news.example/robots.txt", 200, "User-agent: *\nDisallow: /private/")
    http.add_get(
        "https://news.example/sitemap.xml",
        200,
        """<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
        <sitemap><loc>https://news.example/articles/2026-11.xml</loc></sitemap>
        <sitemap><loc>https://news.example/articles/2019-03.xml</loc></sitemap>
        <sitemap><loc>https://news.example/tags/1.xml</loc></sitemap>
        <sitemap><loc>https://news.example/private/x.xml</loc></sitemap>
        </sitemapindex>""",
    )
    http.add_get(
        "https://news.example/articles/2026-11.xml",
        200,
        """<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
        <url><loc>https://news.example/news/umbra-opens-its-metadao-raise</loc>
        <lastmod>2026-11-02</lastmod></url>
        <url><loc>https://news.example/news/umbra-raise-2024</loc><lastmod>2024-05-01</lastmod></url>
        <url><loc>https://news.example/news/bitcoin-hits-a-high</loc></url>
        </urlset>""",
    )
    status = run(session, ["mentions-archive"], ["umbra"], http=http)["mentions-archive"]["umbra"]
    assert status == "ok:1"
    asked = " ".join(http.calls)
    assert "2019-03" not in asked and "tags/1" not in asked and "private" not in asked
    row = session.scalar(select(Evidence).where(Evidence.collector == "mentions"))
    assert row.value_json["title"] == "Umbra Opens Its Metadao Raise"
    assert "hn.algolia" not in asked


def test_archive_dates_and_titles():
    from collectors.sources.archive import parse_sitemap, too_old

    since = __import__("datetime").date(2025, 1, 1)
    assert too_old("https://c.example/articles/2013-8.xml", None, since)
    assert too_old("https://c.example/articles/2024-12.xml", None, since)
    assert not too_old("https://c.example/articles/2025-1.xml", None, since)
    assert not too_old("https://c.example/post-sitemap12.xml", None, since)
    _, arts = parse_sitemap(
        """<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:news="http://www.google.com/schemas/sitemap-news/0.9"
        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">
        <url><loc>https://c.example/news/a-b</loc><image:image><image:title>Editorial</image:title>
        </image:image><news:news><news:title>Real Headline</news:title></news:news></url>
        <url><loc>https://c.example/news/laso-finance-raise</loc><image:image>
        <image:title>Photo</image:title></image:image></url></urlset>"""
    )
    assert [a["title"] for a in arts] == ["Real Headline", "Laso Finance Raise"]
