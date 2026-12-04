from __future__ import annotations

import os
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from collectors.cli import migrate
from collectors.db import make_engine

ROOT = Path(__file__).resolve().parent.parent
SEEDS = ROOT / "seeds"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


# Set TEST_DATABASE_URL=postgresql://... to run the whole suite against Postgres (CI does). Each
# test then gets an empty public schema. Otherwise every test gets a fresh SQLite file.
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture
def engine(tmp_path):
    if TEST_DATABASE_URL:
        url = TEST_DATABASE_URL
        reset = make_engine(url)
        with reset.begin() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE"))
            conn.execute(text("CREATE SCHEMA public"))
        reset.dispose()
    else:
        url = f"sqlite:///{tmp_path / 'test.db'}"
    migrate(url)  # the real migrations, on a fresh DB
    eng = make_engine(url)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine) -> Session:
    s = sessionmaker(bind=engine, expire_on_commit=False)()
    yield s
    s.close()


@pytest.fixture(autouse=True)
def _no_gdelt_wait(monkeypatch):
    monkeypatch.setattr("collectors.sources.mentions.GDELT_GAP_S", 0.0)


@pytest.fixture(autouse=True)
def _no_dotenv(monkeypatch):
    """Tests never read the developer's .env (real API keys); they set what they need."""
    from collectors.config import Settings, get_settings

    monkeypatch.setitem(Settings.model_config, "env_file", None)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
