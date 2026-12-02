import json

import pytest

from collectors.launchpads.metadao import MetaDAOAdapter, parse_dexscreener_pairs
from collectors.launchpads.star import (
    LiveFetchDisabled,
    StarAdapter,
    normalise_github,
    parse_projects,
    star_slug,
)
from tests.conftest import FIXTURES

STAR_FIXTURE = json.loads((FIXTURES / "star/SYNTHETIC_api_projects.json").read_text())
# Synthetic: edge cases (several pairs per token, non-metadao pools, untracked mints).
DEX_FIXTURE = json.loads((FIXTURES / "metadao/SYNTHETIC_dexscreener_tokens.json").read_text())
# Recorded from api.dexscreener.com on 2 Dec 2026.
DEX_RECORDED = json.loads(
    json.loads((FIXTURES / "http/dexscreener/tokens_batch.json").read_text())["response"]["text"]
)

METADAO_SEED = {
    "CARSsxWPkpQWvfyRBwfGMGvysJBHdHGfE46X5MNgmeta": "ripcars",
    "PRVT6TB7uss3FrUd2D9xs2zqDBsa3GbMJMwCQsgmeta": "umbra",
    "LYLikzBQtpa9ZgVrJsqYGQpR3cC1WMJrBHaXGrQmeta": "loyal",
}


# --- Star ---


def test_star_lists_projects_from_fixture():
    projects = StarAdapter(fetch_json=lambda _u: STAR_FIXTURE).list_projects()
    assert [p.slug for p in projects] == ["star-stargwr5", "compute-4wtwlfkm", "play-playu3pk"]
    compute = projects[1]
    assert compute.github == "anilyagiz/tdcc-exact-core"
    assert compute.deployer_wallet == "AmP7LzuR7nx7gkmi3Po9WQkomByLoQNzb6ojeTYQbxcB"
    assert compute.launchpad_url == "https://star.fun/projects/compute-4wtwlfkm"
    assert projects[0].x_handle == "stardotfun"
    assert projects[2].launchpad_verified is False
    assert projects[2].team[0]["x_handle"] == "billtlee"


def test_star_accepts_wrapped_payload():
    assert len(parse_projects({"projects": STAR_FIXTURE})) == 3


def test_star_rejects_unknown_shape():
    with pytest.raises(ValueError):
        parse_projects("nope")


def test_star_detail_by_slug_or_mint():
    a = StarAdapter(fetch_json=lambda _u: STAR_FIXTURE)
    assert a.project_detail("play-playu3pk").ticker == "PLAY"
    assert a.project_detail("PLaYu3PKhGqtmvuwp7GuyTY1PG6JkwgE7R45Zqystar").slug == "play-playu3pk"
    assert a.project_detail("missing") is None


def test_star_live_fetch_off_by_default(monkeypatch):
    monkeypatch.delenv("STAR_LIVE_FETCH", raising=False)
    from collectors.config import get_settings

    get_settings.cache_clear()
    with pytest.raises(LiveFetchDisabled):
        StarAdapter().list_projects()
    get_settings.cache_clear()


def test_star_slug_pattern():
    assert star_slug("TRACE", "TrcHfHQrfCczwT1qJGXNwuh9DYQGpB23zB8XBQ5Star") == "trace-trchfhqr"


@pytest.mark.parametrize(
    ("raw", "want"),
    [
        ("https://github.com/anilyagiz/tdcc-exact-core", "anilyagiz/tdcc-exact-core"),
        ("https://github.com/haga-labs", "haga-labs"),
        ("https://github.com/a/b.git", "a/b"),
        ("haga-labs", "haga-labs"),
        ("", None),
        (None, None),
    ],
)
def test_normalise_github(raw, want):
    assert normalise_github(raw) == want


# --- MetaDAO (via DexScreener, never metadao.fi) ---


def test_metadao_lists_seeded_tokens_with_metadao_pools():
    seen_urls = []

    def fetch(url):
        seen_urls.append(url)
        return DEX_FIXTURE

    projects = MetaDAOAdapter(METADAO_SEED, fetch_json=fetch).list_projects()
    assert sorted(p.slug for p in projects) == ["ripcars", "umbra"]  # loyal has no pool
    cars = next(p for p in projects if p.slug == "ripcars")
    assert cars.extra["pair_address"].startswith(
        "SynthPairCars1"
    )  # deepest metadao pair, not raydium
    assert cars.launchpad_url == "https://metadao.fi/companies/ripcars"
    assert all("metadao.fi" not in u for u in seen_urls)
    assert all(u.startswith("https://api.dexscreener.com/tokens/v1/solana/") for u in seen_urls)


def test_metadao_recorded_response():
    projects = MetaDAOAdapter(METADAO_SEED, fetch_json=lambda _u: DEX_RECORDED).list_projects()
    assert sorted(p.slug for p in projects) == ["loyal", "ripcars", "umbra"]
    assert {p.ticker for p in projects} == {"CARS", "UMBRA", "LOYAL"}
    assert all(p.extra["pair_address"] for p in projects)


def test_metadao_batches_30_mints_per_request():
    seed = {f"Mint{i:040d}meta": f"p{i}" for i in range(65)}
    calls = []
    MetaDAOAdapter(seed, fetch_json=lambda u: calls.append(u) or []).list_projects()
    assert len(calls) == 3
    assert all(len(u.rsplit("/", 1)[1].split(",")) <= 30 for u in calls)


def test_metadao_ignores_untracked_and_rejects_bad_shape():
    out = parse_dexscreener_pairs(DEX_FIXTURE, "u", {})
    assert out == []
    with pytest.raises(ValueError):
        parse_dexscreener_pairs({"pairs": []}, "u", METADAO_SEED)


def test_metadao_detail_and_raises():
    a = MetaDAOAdapter(METADAO_SEED, fetch_json=lambda _u: DEX_FIXTURE)
    assert a.project_detail("umbra").ticker == "UMBRA"
    assert a.project_detail("loyal") is None
    assert a.project_detail("unknown") is None
    assert a.list_raises() == []
