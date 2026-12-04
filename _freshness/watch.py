#!/usr/bin/env python3
"""Watch the official pages this site depends on and report what changed.

Two kinds of source:
  feeds  - Anthropic's change log, release notes, blog and news index.
  cited  - every Anthropic or Claude page a guide links to. When one of
           these changes, the sections that cite it may now be wrong.

Each run fetches every source, reduces it to its visible text, and compares
that text with the last accepted copy. Copies live OUTSIDE the repo (the
state folder), because the repo is public and the pages are not ours.

    python3 _freshness/watch.py            # fetch, compare, write the report
    python3 _freshness/watch.py --accept   # make this run the new baseline

The report lands in <state>/report.md and <state>/report.json.
State folder: $SAG_FRESHNESS_STATE, default ~/.stevesaiguide-freshness.
"""

import argparse
import difflib
import hashlib
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE_ENV = "SAG_FRESHNESS_STATE"
DEFAULT_STATE = "~/.stevesaiguide-freshness"
FEEDS = (
    "https://claude.com/changelog",
    "https://support.claude.com/en/articles/12138966-release-notes",
    "https://claude.com/blog",
    "https://www.anthropic.com/news",
    "https://code.claude.com/docs/en/changelog",
)
SOURCE_HOSTS = (
    "support.claude.com", "code.claude.com", "docs.claude.com",
    "platform.claude.com", "claude.com", "www.anthropic.com", "anthropic.com",
)
CITING_FILES = ("*.html", "site_data.py")
URL_RE = re.compile(r"https?://[^\s\"'<>)\\]+")
SECTION_RE = re.compile(r'<div class="accordion" id="([^"]+)">')
SKIPPED_TAGS = ("script", "style", "noscript", "svg", "template")
# Lines that change on every fetch and say nothing about the product.
VOLATILE_RE = re.compile(r"^(Updated (today|yesterday|over .* ago|this week|.* ago)|\d+ min read)$", re.I)
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
TIMEOUT_SECONDS = 30
WORKERS = 8
DIFF_LINE_LIMIT = 80
STATUS_NEW, STATUS_CHANGED, STATUS_SAME, STATUS_UNREACHABLE = "new", "changed", "same", "unreachable"


class TextExtractor(HTMLParser):
    """Collects the text a reader sees, one line per text node."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIPPED_TAGS:
            self.skip_depth += 1

    def handle_endtag(self, tag):
        if tag in SKIPPED_TAGS and self.skip_depth:
            self.skip_depth -= 1

    def handle_data(self, data):
        line = " ".join(data.split())
        if line and not self.skip_depth and not VOLATILE_RE.match(line):
            self.lines.append(line)


def page_text(html):
    """Visible text of a page, stable across fetches."""
    extractor = TextExtractor()
    extractor.feed(html)
    text = "\n".join(extractor.lines)
    return text


def normalize_url(url):
    cleaned = url.split("#")[0].rstrip(".,;").rstrip("/")
    return cleaned


def is_source(url):
    """An Anthropic or Claude page with a path. A bare home page says nothing."""
    host, _, path = re.sub(r"^https?://", "", url).partition("/")
    wanted = host in SOURCE_HOSTS and bool(path)
    return wanted


def section_at(source, position):
    """Id of the guide section that encloses a character position."""
    ids = [m.group(1) for m in SECTION_RE.finditer(source[:position])]
    section = ids[-1] if ids else ""
    return section


def citations_in(path):
    """(url, 'file#section') for every source URL in one file."""
    source = path.read_text(encoding="utf-8")
    found = []
    for match in URL_RE.finditer(source):
        url = normalize_url(match.group(0))
        if is_source(url):
            section = section_at(source, match.start())
            where = f"{path.name}#{section}" if section else path.name
            found.append((url, where))
    return found


def cited_sources(root=ROOT):
    """Map each cited source URL to the places that cite it."""
    cited = {}
    paths = sorted(p for pattern in CITING_FILES for p in root.glob(pattern))
    for path in paths:
        for url, where in citations_in(path):
            cited.setdefault(url, set()).add(where)
    ordered = {url: sorted(places) for url, places in sorted(cited.items())}
    return ordered


def all_sources(root=ROOT):
    """Every URL to watch: feeds first, then cited pages."""
    sources = {url: ["(feed)"] for url in FEEDS}
    for url, places in cited_sources(root).items():
        sources.setdefault(url, []).extend(places)
    return sources


def fetch(url):
    """(text, error). One of them is empty."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    text, error = "", ""
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            text = page_text(response.read().decode("utf-8", errors="replace"))
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        error = f"{type(exc).__name__}: {exc}"
    if not text and not error:
        error = "empty page"
    return text, error


def slug(url):
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
    return digest


def state_dir():
    folder = Path(os.environ.get(STATE_ENV, DEFAULT_STATE)).expanduser()
    return folder


def text_diff(old, new):
    """Unified diff of two texts, capped so a report stays readable."""
    lines = list(difflib.unified_diff(old.splitlines(), new.splitlines(), "accepted", "today", lineterm="", n=1))
    body = lines[2:]
    if len(body) > DIFF_LINE_LIMIT:
        body = body[:DIFF_LINE_LIMIT] + [f"... {len(body) - DIFF_LINE_LIMIT} more diff lines"]
    return body


def compare(url, places, text, error, snapshots):
    """One report entry for one source."""
    accepted = snapshots / f"{slug(url)}.txt"
    entry = {"url": url, "cited_by": places, "status": STATUS_SAME, "diff": [], "error": error}
    if error:
        entry["status"] = STATUS_UNREACHABLE
    elif not accepted.exists():
        entry["status"] = STATUS_NEW
    elif accepted.read_text(encoding="utf-8") != text:
        entry["status"] = STATUS_CHANGED
        entry["diff"] = text_diff(accepted.read_text(encoding="utf-8"), text)
    return entry


def check_one(item, state):
    """Fetch one source, park its text in pending/, and compare."""
    url, places = item
    text, error = fetch(url)
    if text:
        (state / "pending" / f"{slug(url)}.txt").write_text(text, encoding="utf-8")
    entry = compare(url, places, text, error, state / "snapshots")
    return entry


def render_entry(entry):
    lines = [f"### {entry['url']}", f"Cited by: {', '.join(entry['cited_by'])}"]
    if entry["error"]:
        lines.append(f"Error: {entry['error']}")
    if entry["diff"]:
        lines += ["```diff", *entry["diff"], "```"]
    block = "\n".join(lines)
    return block


def render_report(entries):
    """Markdown report: counts, then every source that needs a look."""
    counts = {s: sum(e["status"] == s for e in entries) for s in (STATUS_CHANGED, STATUS_NEW, STATUS_UNREACHABLE, STATUS_SAME)}
    parts = [f"# Freshness watch, {date.today().isoformat()}", "", ", ".join(f"{n} {s}" for s, n in counts.items())]
    for status in (STATUS_CHANGED, STATUS_UNREACHABLE, STATUS_NEW):
        chosen = [e for e in entries if e["status"] == status]
        if chosen:
            parts += ["", f"## {status.capitalize()} ({len(chosen)})", ""]
            parts += [e["url"] for e in chosen] if status == STATUS_NEW else [render_entry(e) + "\n" for e in chosen]
    report = "\n".join(parts) + "\n"
    return report


def run_watch(state, root=ROOT):
    """Fetch and compare every source; write the report; return entries."""
    pending = state / "pending"
    if pending.exists():
        shutil.rmtree(pending)
    for folder in (pending, state / "snapshots"):
        folder.mkdir(parents=True, exist_ok=True)
    items = list(all_sources(root).items())
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        entries = list(pool.map(lambda item: check_one(item, state), items))
    (state / "report.json").write_text(json.dumps(entries, indent=1), encoding="utf-8")
    (state / "report.md").write_text(render_report(entries), encoding="utf-8")
    return entries


def accept(state):
    """Promote the last run's pages to the accepted baseline."""
    pending = sorted((state / "pending").glob("*.txt"))
    for path in pending:
        shutil.copyfile(path, state / "snapshots" / path.name)
    count = len(pending)
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--accept", action="store_true", help="make the last run the new baseline")
    args = parser.parse_args()
    state = state_dir()
    if args.accept:
        print(f"accepted {accept(state)} pages as the baseline in {state}/snapshots")
        code = 0
    else:
        entries = run_watch(state)
        print(render_report(entries).split("\n")[2])
        print(f"report: {state}/report.md")
        code = 0
    return code


if __name__ == "__main__":
    sys.exit(main())
