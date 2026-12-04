"""Read-only queries against the production database, for checking what the live site shows.

Usage: .venv/bin/python scripts/prod_read.py "SELECT count(*) FROM people" ["SELECT ..."]

Safety: only SELECT/WITH statements are accepted, and the connection is put in read-only mode,
so Postgres itself refuses any write even if one slipped past the check.
Reads DATABASE_URL from the environment, else from web/.env.local (whose query string is
malformed, `sslmode=require=`, so it is rebuilt here).
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

ENV_FILE = Path(__file__).resolve().parent.parent / "web" / ".env.local"


def database_url() -> str:
    raw = os.environ.get("DATABASE_URL")
    if not raw and ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            if line.startswith("DATABASE_URL="):
                raw = line.split("=", 1)[1].strip().strip('"')
    if not raw or not raw.startswith("postgres"):
        sys.exit("No Postgres DATABASE_URL in the environment or web/.env.local")
    base = re.sub(r"\?.*$", "", raw)
    return re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", base) + "?sslmode=require"


def is_read_only(sql: str) -> bool:
    s = sql.strip().rstrip(";")
    return bool(re.match(r"(?is)^(select|with)\b", s)) and ";" not in s


def main(queries: list[str]) -> None:
    bad = [q for q in queries if not is_read_only(q)]
    if bad or not queries:
        sys.exit(f"Only single SELECT/WITH statements are allowed: {bad or 'none given'}")
    engine = create_engine(database_url())
    with engine.connect() as conn:
        conn.execute(text("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY"))
        for q in queries:
            print(">", q)
            for row in conn.execute(text(q)):
                print(tuple(row))


if __name__ == "__main__":
    assert is_read_only("select 1") and not is_read_only("delete from people")
    assert not is_read_only("select 1; drop table people")
    main(sys.argv[1:])
