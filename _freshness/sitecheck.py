#!/usr/bin/env python3
"""Static checks a copy edit can break, compared against the live site.

Looks at every page in the repo root for:
  - <div> tags that do not balance
  - an id used twice on one page
  - a link to #anchor or page.html#anchor that points at nothing

The same checks run on `main` (what is live). Only problems that are NEW
on the working tree fail, so an old defect does not block a fresh edit.

    python3 _freshness/sitecheck.py            # compare with main
    python3 _freshness/sitecheck.py --base REF # compare with another ref

It cannot click anything. Search, the Prompt Coach and the menus need a
browser test whenever a change touches a script or a stylesheet.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE = "main"
ID_RE = re.compile(r'\bid="([^"]+)"')
HREF_RE = re.compile(r'\bhref="([^"]+)"')
DIV_OPEN_RE = re.compile(r"<div\b")
DIV_CLOSE_RE = re.compile(r"</div>")
EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "tel:", "javascript:", "//")


def page_ids(source):
    ids = ID_RE.findall(source)
    return ids


def div_problems(name, source):
    opened, closed = len(DIV_OPEN_RE.findall(source)), len(DIV_CLOSE_RE.findall(source))
    problems = [] if opened == closed else [f"{name}: div tags do not balance ({opened} open, {closed} close)"]
    return problems


def duplicate_problems(name, source):
    ids = page_ids(source)
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    problems = [f"{name}: id used more than once: {i}" for i in repeated]
    return problems


def anchor_target(name, href):
    """(page, anchor) for a local link with an anchor, else None."""
    target = None
    if "#" in href and not href.startswith(EXTERNAL_PREFIXES):
        page, _, anchor = href.partition("#")
        page = page.split("?")[0] or name
        if anchor and page.endswith(".html"):
            target = (page, anchor)
    return target


def anchor_problems(name, source, pages):
    """Links whose page exists in the set but whose anchor does not."""
    problems = []
    for href in sorted(set(HREF_RE.findall(source))):
        target = anchor_target(name, href)
        if target and target[0] in pages and target[1] not in page_ids(pages[target[0]]):
            problems.append(f"{name}: link to missing anchor {href}")
    return problems


def problems_in(pages):
    """Every problem across a {name: html} set, as a set of strings."""
    found = set()
    for name, source in pages.items():
        found.update(div_problems(name, source))
        found.update(duplicate_problems(name, source))
        found.update(anchor_problems(name, source, pages))
    return found


def working_pages(root=ROOT):
    pages = {p.name: p.read_text(encoding="utf-8") for p in sorted(root.glob("*.html"))}
    return pages


def base_pages(ref, root=ROOT):
    """The same pages as they stand at a git ref."""
    listing = subprocess.run(["git", "ls-tree", "--name-only", ref], cwd=root, capture_output=True, text=True, check=True)
    names = [n for n in listing.stdout.splitlines() if n.endswith(".html")]
    pages = {}
    for name in names:
        shown = subprocess.run(["git", "show", f"{ref}:{name}"], cwd=root, capture_output=True, text=True, check=True)
        pages[name] = shown.stdout
    return pages


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default=DEFAULT_BASE, help="git ref that stands for the live site")
    args = parser.parse_args()
    now, before = problems_in(working_pages()), problems_in(base_pages(args.base))
    new, old = sorted(now - before), sorted(now & before)
    for line in new:
        print(f"FAIL  {line}")
    for line in old:
        print(f"KNOWN {line}")
    print(f"{len(new)} new, {len(old)} already on {args.base}.")
    code = 1 if new else 0
    return code


if __name__ == "__main__":
    sys.exit(main())
