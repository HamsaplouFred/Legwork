"""DexScreener source links must fit evidence.source_url (String(1024))."""

from collectors.sources.market import URL, cite_url

MINT = "So11111111111111111111111111111111111111112"  # 43 chars, like real mints


def test_cite_url_fits_column_for_many_deployer_mints():
    """protects=the hourly market run saving deployer_mints_market; fails_when=a deployer with
    30+ tokens makes a source_url over 1024 chars and Postgres rejects the row;
    no_claim=that every mint appears in the link (the full list is in the row's value)."""
    url = cite_url([f"{i:02d}{MINT}" for i in range(60)])
    assert len(url) <= 1024
    assert url.startswith(URL.format(mints=""))


def test_cite_url_keeps_short_lists_whole():
    assert cite_url(["b", "a"]) == URL.format(mints="a,b")
