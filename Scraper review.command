#!/bin/zsh
# Double-click to open the scraper review page on the live (Neon) data. Close this window to stop.
cd "$(dirname "$0")" || exit 1
url=$(grep -E '^DATABASE_URL=' web/.env.local 2>/dev/null | head -1 | cut -d= -f2- | tr -d "\"'")
if [[ -z "$url" ]]; then
  echo "No DATABASE_URL in web/.env.local, so this can't reach the live data."
  read -k1 "?Press any key to close."
  exit 1
fi
# web/.env.local's query string is malformed (sslmode=require=); rebuild it
export DATABASE_URL="${url%%\?*}?sslmode=require"
.venv/bin/python -m collectors.cli review
