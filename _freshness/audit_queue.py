#!/usr/bin/env python3
"""Name the guide sections that have gone longest without a recorded check.

A change on Anthropic's side is caught by watch.py. A claim that was wrong
from the day it was written is not. So each run also re-reads a few
sections against their sources, oldest first, and records the check in
site_data.SECTION_CHECKS. Sections never checked come first, in path order.

    python3 _freshness/audit_queue.py        # the next 3
    python3 _freshness/audit_queue.py -n 5
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from site_data import GUIDES, SECTION_CHECKS  # noqa: E402

SECTION_RE = re.compile(r'<div class="accordion" id="([^"]+)">')
DEFAULT_COUNT = 3
NEVER = ""


def all_sections(root=ROOT):
    """(page, section id) for every guide section, in path order."""
    sections = []
    for guide in GUIDES:
        source = (root / guide.file).read_text(encoding="utf-8")
        sections += [(guide.file, section_id) for section_id in SECTION_RE.findall(source)]
    return sections


def queue(sections, checks, count):
    """The `count` sections with the oldest recorded check."""
    order = {section: index for index, section in enumerate(sections)}
    ranked = sorted(sections, key=lambda s: (checks.get(s, NEVER), order[s]))
    chosen = ranked[:count]
    return chosen


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("-n", type=int, default=DEFAULT_COUNT, help="how many sections to list")
    args = parser.parse_args()
    sections = all_sections()
    unchecked = sum(1 for s in sections if s not in SECTION_CHECKS)
    for page, section_id in queue(sections, SECTION_CHECKS, args.n):
        print(f"{page}#{section_id}  last check: {SECTION_CHECKS.get((page, section_id), 'never')}")
    print(f"{unchecked} of {len(sections)} sections have no recorded check.")
    code = 0
    return code


if __name__ == "__main__":
    sys.exit(main())
