#!/usr/bin/env python3
"""Name the guide sections that have gone longest without a recorded check.

A change on Anthropic's side is caught by watch.py. A claim that was wrong
from the day it was written is not. So each run also re-reads a few
sections against their sources and records the check in
site_data.SECTION_CHECKS. The order:

  1. sections someone reported a problem in (site_data.AUDIT_FLAGS), until
     a source check dated after the report clears the flag
  2. sections with no recorded check, in path order
  3. sections revised but never read against sources, oldest first
  4. sections with a source check, oldest first

    python3 _freshness/audit_queue.py        # the next 3
    python3 _freshness/audit_queue.py -n 5
"""

import argparse
import re
import sys
from pathlib import Path
from typing import assert_never

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from site_data import AUDIT_FLAGS, GUIDES, SECTION_CHECKS, CheckKind  # noqa: E402

SECTION_RE = re.compile(r'<div class="accordion" id="([^"]+)">')
DEFAULT_COUNT = 3
NEVER = ""
TIER_FLAGGED, TIER_UNCHECKED, TIER_REVISED, TIER_SOURCED = range(4)


def all_sections(root=ROOT):
    """(page, section id) for every guide section, in path order."""
    sections = []
    for guide in GUIDES:
        source = (root / guide.file).read_text(encoding="utf-8")
        sections += [(guide.file, section_id) for section_id in SECTION_RE.findall(source)]
    return sections


def flag_stands(section, checks, flags):
    """A report stands until a source check dated after it.

    A check made the same day does not clear it: the weekly check and the
    outside check run on the same Monday, check first, so a same-day report
    is about text that had already been checked.
    """
    reported = flags.get(section, NEVER)
    check = checks.get(section)
    cleared = (check is not None and check.kind is CheckKind.SOURCE
               and check.date > reported)
    stands = bool(reported) and not cleared
    return stands


def tier(section, checks, flags):
    """Which of the four queue groups a section falls in."""
    check = checks.get(section)
    if flag_stands(section, checks, flags):
        group = TIER_FLAGGED
    elif check is None:
        group = TIER_UNCHECKED
    elif check.kind is CheckKind.REVISED:
        group = TIER_REVISED
    elif check.kind is CheckKind.SOURCE:
        group = TIER_SOURCED
    else:
        assert_never(check.kind)
    return group


def queue(sections, checks, flags, count):
    """The `count` sections most in need of a source check."""
    order = {section: index for index, section in enumerate(sections)}

    def rank(section):
        check = checks.get(section)
        group = tier(section, checks, flags)
        since = flags[section] if group == TIER_FLAGGED else (check.date if check else NEVER)
        key = (group, since, order[section])
        return key

    chosen = sorted(sections, key=rank)[:count]
    return chosen


def describe(section, checks, flags):
    """One report line for a queued section."""
    check = checks.get(section)
    last = f"{check.date} ({check.kind.value})" if check else "never"
    note = f"  reported {flags[section]}" if flag_stands(section, checks, flags) else ""
    line = f"{section[0]}#{section[1]}  last check: {last}{note}"
    return line


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("-n", type=int, default=DEFAULT_COUNT, help="how many sections to list")
    args = parser.parse_args()
    sections = all_sections()
    unchecked = sum(1 for s in sections if s not in SECTION_CHECKS)
    sourced = sum(1 for s in sections
                  if s in SECTION_CHECKS and SECTION_CHECKS[s].kind is CheckKind.SOURCE)
    for section in queue(sections, SECTION_CHECKS, AUDIT_FLAGS, args.n):
        print(describe(section, SECTION_CHECKS, AUDIT_FLAGS))
    print(f"{sourced} of {len(sections)} sections have a source check; "
          f"{unchecked} have no recorded check.")
    code = 0
    return code


if __name__ == "__main__":
    sys.exit(main())
