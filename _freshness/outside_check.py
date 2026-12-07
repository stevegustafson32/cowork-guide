#!/usr/bin/env python3
"""Build the bundle for the monthly outside check: the prompt, then guide text.

A model from another vendor reads the bundle and reports what it would
correct. Nothing here calls that model; RUNBOOK.md has the command. The
guides are split into three groups so one call stays small, and each group
comes up every third month.

    python3 _freshness/outside_check.py                  # this month's group
    python3 _freshness/outside_check.py prompting.html   # named pages
    python3 _freshness/outside_check.py --list           # show the groups
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import watch  # noqa: E402
from site_blocks import closing_div  # noqa: E402
from site_data import GUIDES  # noqa: E402

PROMPT_FILE = HERE / "outside-check-prompt.md"
PROMPT_START = "\n---\n"
TEXT_HEADING = "=== GUIDE TEXT ==="
GROUPS = (
    ("prompting.html", "claude-writing.html"),
    ("beginner.html", "level-2.html", "claude-plugins.html"),
    ("workflows.html", "claude-code-2.html", "claude-design.html",
     "claude-office.html", "claude-everywhere.html"),
)
SECTION_RE = watch.SECTION_RE
STAMP_RE = re.compile(r"<!-- SAG-CHECKED:START.*?<!-- /SAG-CHECKED:END -->", re.S)
LINK_TAG = "a"
OUTSIDE_LINK = "http"


class LinkedText(watch.TextExtractor):
    """Visible text, with each outside link's address after its text."""

    def __init__(self):
        super().__init__()
        self.pending = []

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag == LINK_TAG:
            href = dict(attrs).get("href") or ""
            self.pending.append(href if href.startswith(OUTSIDE_LINK) else "")

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if tag == LINK_TAG and self.pending:
            href = self.pending.pop()
            if href and not self.skip_depth:
                self.lines.append(f"({href})")


def linked_text(html):
    extractor = LinkedText()
    extractor.feed(html)
    text = "\n".join(extractor.lines)
    return text


def section_texts(page, source):
    """(heading, text) for each section of one guide, in page order. Each
    stops at its own closing tag, so the page footer and byline stay out."""
    cleaned = STAMP_RE.sub("", source)
    sections = []
    for match in SECTION_RE.finditer(cleaned):
        end = closing_div(cleaned, match.start())
        sections.append((f"## {page}#{match.group(1)}", linked_text(cleaned[match.start():end])))
    return sections


def group_for(month):
    """The pages checked in a given month (1 to 12)."""
    pages = GROUPS[month % len(GROUPS)]
    return pages


def prompt_text(prompt_file=PROMPT_FILE):
    """The prompt proper: everything after the file's first rule line."""
    raw = prompt_file.read_text(encoding="utf-8")
    if PROMPT_START not in raw:
        raise ValueError(f"{prompt_file.name} has no '---' line before the prompt")
    prompt = raw.split(PROMPT_START, 1)[1].strip()
    return prompt


def bundle(pages, root=ROOT, today=None):
    """The whole text to hand the outside model."""
    day = today or date.today().isoformat()
    parts = [prompt_text(), f"Today's date: {day}.", TEXT_HEADING]
    for page in pages:
        source = (root / page).read_text(encoding="utf-8")
        for heading, text in section_texts(page, source):
            parts.append(f"{heading}\n{text}")
    text = "\n\n".join(parts) + "\n"
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pages", nargs="*", help="guide files; default is this month's group")
    parser.add_argument("--root", type=Path, default=ROOT, help="folder holding the pages")
    parser.add_argument("--list", action="store_true", help="print the groups and exit")
    args = parser.parse_args()
    known = {guide.file for guide in GUIDES}
    pages = tuple(args.pages) or group_for(date.today().month)
    unknown = [page for page in pages if page not in known]
    if unknown:
        raise SystemExit(f"not a guide: {', '.join(unknown)}")
    if args.list:
        output = "\n".join(f"{index}: {' '.join(group)}" for index, group in enumerate(GROUPS)) + "\n"
    else:
        output = bundle(pages, args.root)
    sys.stdout.write(output)
    code = 0
    return code


if __name__ == "__main__":
    sys.exit(main())
