"""The review page: `python -m collectors.cli review` opens it at http://127.0.0.1:8765.

Runs only on this computer (bound to 127.0.0.1). Every form carries a token made at start-up, so
another website can't post corrections through your browser. Post text is escaped: it is written
by strangers on X.
"""

from __future__ import annotations

import contextlib
import secrets
import webbrowser
from datetime import UTC, datetime, timedelta
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

from sqlalchemy.engine import Engine

from collectors.ai.triage import SENTIMENTS, TOPICS
from collectors.db import session_scope
from collectors.review import TOPIC_LABEL, Filters, apply_review, load, status
from collectors.runlog import JOB_LABEL, SOCIAL_EVERY, plain

SHOWS = {
    "all": "Everything",
    "unchecked": "Sorted, not checked yet",
    "signals": "Marked as news",
    "fixed": "You fixed",
    "skipped": "Skipped (too small to sort)",
}
HEADS = "".join(f'<th class="n">{h}</th>' for h in ("Posts", "Sorted", "News", "Checked"))
EMPTY = "<p>No posts here yet. The scraper runs every 3 hours once XQUIK_API_KEY is set.</p>"
SENTIMENT_MARK = {"positive": "+ positive", "negative": "− negative", "mixed": "± mixed",
                  "neutral": "• neutral"}  # fmt: skip
CSS = """
body{font:15px/1.5 Chivo,system-ui,sans-serif;background:#e4e3df;color:#161613;margin:0}
main{max-width:1100px;margin:0 auto;padding:24px}
h1{font:300 40px Archivo,system-ui;margin:0 0 4px} h2{font-size:18px;margin:28px 0 8px}
.mono,table{font-family:"Chivo Mono",ui-monospace,monospace;font-size:13px}
table{border-collapse:collapse;width:100%} td,th{padding:4px 8px;border-bottom:1px solid #c9c7c0;
text-align:left} th{font-weight:400;color:#5c5a54} .n{text-align:right}
a{color:inherit} .muted{color:#5c5a54} form.f{display:inline}
.post{background:#f2f1ed;border:1px solid #c9c7c0;margin:12px 0;padding:12px 14px}
.post.checked{border-left:4px solid #3c7a4a} .post.fixed{border-left:4px solid #a8742a}
.text{white-space:pre-wrap;margin:8px 0} .picked{display:flex;flex-wrap:wrap;gap:6px 18px}
.tag{border:1px solid #8d8a82;padding:0 6px;font-size:13px} .news{background:#161613;color:#fff}
button{font:inherit;padding:2px 10px;cursor:pointer} select,input{font:inherit}
details{margin-top:8px} .fix label{margin-right:12px}
"""


def _when(dt: datetime) -> str:
    dt = dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    return dt.astimezone().strftime("%d %b %H:%M")


def _link(f: Filters, **change: Any) -> str:
    params = {"days": f.days, "search": f.search, "show": f.show, **change}
    return "/?" + urlencode({k: v for k, v in params.items() if v not in ("", None)})


def _picked(post, project: str | None) -> str:
    """What the AI decided, in words."""
    st = status(post)
    if st == "skipped":
        return ('<span class="muted">Not sorted: small account and little engagement, so it '
                "wasn't worth paying to sort.</span>")  # fmt: skip
    if st == "waiting":
        return '<span class="muted">Waiting: will be sorted on the next run.</span>'
    m = post.mentions or {}
    named = [*(f"${t}" for t in m.get("tickers", [])), *m.get("projects", [])]
    parts = [
        f'<span class="tag">{escape(TOPIC_LABEL.get(post.topic, post.topic))}</span>',
        f"<span>{SENTIMENT_MARK.get(post.sentiment, '?')}</span>",
        '<span class="tag news">News</span>' if post.signal else "<span>Not news</span>",
        f"<span>Names: {escape(', '.join(named)) or 'nothing'}</span>",
    ]
    if project:
        parts.append(f"<span>Goes to: <b>{escape(project)}</b>'s page</span>")
    elif named:
        parts.append("<span>Goes to: Radar, if others post about it too</span>")
    else:
        parts.append('<span class="muted">Goes nowhere (kept for counts)</span>')
    if post.note:
        parts.append(f'<span class="muted">AI note: {escape(post.note)}</span>')
    return " ".join(parts)


def _review_note(post, projects: dict[int, str]) -> str:
    r = post.review
    if not r:
        return ""
    if r["verdict"] == "right":
        return '<div class="mono">✓ You marked this right.</div>'
    was = r.get("was") or {}
    before = [
        TOPIC_LABEL.get(was.get("topic") or "", "unsorted"),
        was.get("sentiment") or "?",
        "news" if was.get("signal") else "not news",
        projects.get(was.get("project_id"), "no project"),
    ]
    why = f" · why: {escape(r['why'])}" if r.get("why") else ""
    said = escape(" · ".join(before))
    return f'<div class="mono">✎ You fixed this. The AI had said: {said}{why}</div>'


def _fix_form(post, slug: str | None, data: dict[str, Any], token: str, back: str) -> str:
    def opts(values, current, label=lambda v: v):
        return "".join(
            f'<option value="{escape(v)}"{" selected" if v == current else ""}>{escape(label(v))}'
            "</option>"
            for v in values
        )

    projects = '<option value="">None (not about a tracked project)</option>' + "".join(
        f'<option value="{escape(s)}"{" selected" if s == slug else ""}>{escape(n)}</option>'
        for _i, s, n in data["projects"]
    )
    hidden = (
        f'<input type="hidden" name="token" value="{token}">'
        f'<input type="hidden" name="id" value="{post.id}">'
        f'<input type="hidden" name="back" value="{escape(back)}">'
    )
    right = (
        f'<form class="f" method="post" action="/review">{hidden}'
        '<button name="verdict" value="right">✓ Sorted right</button></form>'
        if post.topic
        else ""
    )
    topics = opts(TOPICS, post.topic, lambda v: TOPIC_LABEL[v])
    news = opts(("yes", "no"), "yes" if post.signal else "no")
    return f"""{right}
<details><summary>✎ Fix it</summary><form class="fix" method="post" action="/review">{hidden}
<label>About <select name="topic">{topics}</select></label>
<label>Feeling <select name="sentiment">{opts(SENTIMENTS, post.sentiment)}</select></label>
<label>News? <select name="signal">{news}</select></label>
<label>Project <select name="project">{projects}</select></label><br>
<label>Why (optional, the AI reads this) <input name="why" size="60"></label>
<button name="verdict" value="fixed">Save fix</button></form></details>"""


def _runs(data: dict[str, Any]) -> str:
    """Recent job runs, newest first, with problems in plain words."""
    now = datetime.now(UTC)
    nxt = data["next_social"]
    mins = int((nxt - now).total_seconds() // 60)
    wait = f"{mins // 60}h {mins % 60}m"
    head = (f'<p class="mono">Next X scraper run: about {_when(nxt)} (in {wait}). '
            "GitHub sometimes starts it a few minutes late.</p>")  # fmt: skip
    last_social = next((r for r in data["runs"] if r.job == "social"), None)
    if last_social and now - _aware(last_social.started_at) > SOCIAL_EVERY + timedelta(hours=1):
        head += ('<p class="mono">⚠ No X scraper run has reported in over 4 hours. GitHub may have '
                 "stopped it; tell Claude.</p>")  # fmt: skip
    if not data["runs"]:
        return head + "<p>No runs recorded yet. They show here after the next run.</p>"
    rows = []
    for r in data["runs"]:
        took = int((_aware(r.finished_at) - _aware(r.started_at)).total_seconds() // 60)
        result = "✓ Worked" if r.ok else "✕ Had problems"
        posts = "" if r.new_posts is None else f"{r.new_posts:,} new posts"
        problems = "".join(
            f"<li>{escape(plain(p))}<br><span class='muted'>{escape(p[:200])}</span></li>"
            for p in r.problems
        )
        rows.append(
            f"<tr><td>{_when(r.started_at)}</td><td>{escape(JOB_LABEL.get(r.job, r.job))}</td>"
            f"<td>{result}</td><td class='n'>{posts}</td><td class='n'>{took} min</td></tr>"
            + (f"<tr><td></td><td colspan='4'><ul>{problems}</ul></td></tr>" if problems else "")
        )
    heads = "<tr><th>Started</th><th>Job</th><th>Result</th><th class='n'>Collected</th>"
    return f"{head}<table>{heads}<th class='n'>Took</th></tr>{''.join(rows)}</table>"


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def render(data: dict[str, Any], f: Filters, token: str) -> str:
    back = _link(f)
    names = {i: n for i, _s, n in data["projects"]}
    rows = "".join(
        f'<tr><td><a href="{escape(_link(f, search=label))}">{escape(label)}</a></td>'
        f'<td class="n">{s["found"]}</td><td class="n">{s["sorted"]}</td>'
        f'<td class="n">{s["signals"]}</td><td class="n">{s["checked"]}</td></tr>'
        for label, s in data["searches"].items()
    )
    shows = " · ".join(
        f"<b>{v}</b>" if k == f.show else f'<a href="{escape(_link(f, show=k))}">{v}</a>'
        for k, v in SHOWS.items()
    )
    days = " · ".join(
        f"<b>{d} days</b>" if d == f.days else f'<a href="{escape(_link(f, days=d))}">{d} days</a>'
        for d in (1, 3, 7, 30)
    )
    accuracy = (
        f"You've checked {data['checked']} posts; the AI was right on {data['right']} of "
        f"{data['checked']}."
        if data["checked"]
        else "You haven't checked any posts yet."
    )
    posts = []
    for post, project, slug, label in data["posts"]:
        fixed = (post.review or {}).get("verdict") == "fixed"
        picked_by = "Now labelled" if fixed else "AI picked"
        cls = "post" + (" fixed" if (post.review or {}).get("verdict") == "fixed" else
                        " checked" if post.review else "")  # fmt: skip
        n = post.author_followers
        followers = f"{n:,} followers" if n else "? followers"
        posts.append(f"""<div class="{cls}">
<div class="mono muted">{escape(label)} · {_when(post.posted_at)} ·
<a href="{escape(post.url)}" target="_blank" rel="noopener">@{escape(post.author_handle)}</a> ·
{followers} · {engagement_text(post)}</div>
<div class="text">{escape(post.text)}</div>
<div class="picked"><b>{picked_by}:</b> {_picked(post, project)}</div>
{_review_note(post, names)}{_fix_form(post, slug, data, token, back)}</div>""")
    search_note = (
        f' Showing only <b>{escape(f.search)}</b> (<a href="{escape(_link(f, search=""))}">all '
        "searches</a>)."
        if f.search
        else ""
    )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Scraper review · UpNComing</title><style>{CSS}</style></head><body><main>
<h1>Scraper review</h1>
<p>Everything the X scraper collected and how the AI sorted it. Mark a post right, or fix it: a fix
changes the post now, and the AI sees your fixes as examples every time it sorts new posts.</p>
<p class="mono">{data["total"]} posts collected in the last {f.days} days · {accuracy}</p>
<p class="mono">{days}</p>
<h2>Recent runs</h2>
{_runs(data)}
<h2>What each search found</h2>
<table><tr><th>Search</th>{HEADS}</tr>{rows}</table>
<h2>Posts</h2><p class="mono">{shows}</p>
<p>{data["matching"]} posts match; showing the newest {len(data["posts"])}.{search_note}</p>
{"".join(posts) or EMPTY}
</main></body></html>"""


def engagement_text(post) -> str:
    bits = [(post.likes, "likes"), (post.reposts, "reposts"), (post.replies, "replies")]
    return ", ".join(f"{n:,} {w}" for n, w in bits if n) or "no engagement"


def make_handler(engine: Engine, token: str, port: int) -> type[BaseHTTPRequestHandler]:
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: str = "", location: str | None = None) -> None:
            self.send_response(code)
            if location:
                self.send_header("Location", location)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode())

        def do_GET(self) -> None:
            if self.headers.get("Host") not in hosts:
                return self._send(403, "wrong host")
            if urlparse(self.path).path != "/":
                return self._send(404, "not found")
            q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
            try:
                f = Filters(
                    days=min(max(int(q.get("days", 3)), 1), 90),
                    search=q.get("search", ""),
                    show=q.get("show", "all") if q.get("show") in SHOWS else "all",
                )
            except ValueError:
                f = Filters()
            with session_scope(engine) as s:
                self._send(200, render(load(s, f), f, token))

        def do_POST(self) -> None:
            if self.headers.get("Host") not in hosts or self.path != "/review":
                return self._send(403, "forbidden")
            length = min(int(self.headers.get("Content-Length") or 0), 10_000)
            form = {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode()).items()}
            if not secrets.compare_digest(form.get("token", ""), token):
                return self._send(403, "stale page: reload it and try again")
            fixed = form.get("verdict") == "fixed"
            try:
                with session_scope(engine) as s:
                    apply_review(
                        s, int(form.get("id", 0)), form.get("verdict", ""),
                        topic=form.get("topic") if fixed else None,
                        sentiment=form.get("sentiment") if fixed else None,
                        signal=(form.get("signal") == "yes") if fixed else None,
                        project_slug=form.get("project", "") if fixed else None,
                        why=form.get("why", ""),
                    )  # fmt: skip
            except ValueError as exc:
                return self._send(400, escape(str(exc)))
            back = form.get("back", "/")
            self._send(303, location=back if back.startswith("/?") or back == "/" else "/")

        def log_message(self, format: str, *args: Any) -> None:
            pass

    return Handler


def serve(engine: Engine, port: int = 8765, open_browser: bool = True) -> None:
    token = secrets.token_urlsafe(16)
    server = HTTPServer(("127.0.0.1", port), make_handler(engine, token, port))
    url = f"http://127.0.0.1:{port}/"
    print(f"Scraper review at {url} (Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    with contextlib.suppress(KeyboardInterrupt):
        server.serve_forever()
