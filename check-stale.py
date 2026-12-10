#!/usr/bin/env python3
"""Lint the site before a push.

Catches the drift that reading cannot: product names the app no longer
uses, guide counts that disagree with the path, links to anchors that are
gone, and a search index older than the pages it describes.

    python3 check-stale.py

Exits 1 when anything FAILs. WARN lines are for a human to judge.
"""

import importlib.util
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import NamedTuple

import citation_lint
from site_data import CITATIONS, EXTRA_PAGES, GUIDES, NUMBER_WORDS

ROOT = Path(__file__).parent
GUIDE_ORDER = [guide.file for guide in GUIDES]
GUIDE_FILES = set(GUIDE_ORDER)
SITE_URL = "https://stevesaiguide.com/"
HOME_PAGE = "index.html"
INDEX_FILE = "search-index.json"
SITEMAP_FILE = "sitemap.xml"
SEARCH_SCRIPT = "search.js"
INDEX_BUILDER = "build-search-index.py"
INDEX_FIELDS = {"url", "label", "kind", "title", "desc", "headings", "text"}
WRITING_GUIDE = "claude-writing.html"  # teaches the banned list, so it names it

FAIL, WARN = "FAIL", "WARN"

NAV_BLOCK_RE = re.compile(
    r"<!-- SAG-NAV:START.*?<!-- SAG-NAV:END -->"
    r"|<!-- SAG-CHANGELOG -->.*?<!-- /SAG-CHANGELOG -->", re.S)
NON_TEXT_RE = re.compile(r"<(script|style)\b.*?</\1>", re.S | re.I)
TAG_RE = re.compile(r"<[^>]*>")

# Names and versions the product has moved past. A hit is a FAIL unless the
# same line matches an entry in STALE_ALLOWED.
STALE_RULES = {
    "Cowork named as a separate product": re.compile(r"\bCowork\b"),
    "old settings name": re.compile(r"Global instructions"),
    "superseded model: Opus 5": re.compile(r"\bOpus 5(?![.\d])"),
    "superseded model: Sonnet 5": re.compile(r"\bSonnet 5(?![.\d])"),
    "superseded model: Fable 5": re.compile(r"\bFable 5(?![.\d])"),
    "superseded model: Fable 5.1": re.compile(r"\bFable 5\.1\b"),
    "superseded model: Haiku 4.5": re.compile(r"\bHaiku 4\.5\b"),
    "computer use is no longer Mac only": re.compile(r"Mac only"),
    "menu path moved to the Plugins page": re.compile(
        r"Customize(?:</strong>)?(?: &rarr;|,| in the sidebar)"
    ),
    "not Anthropic's name: Claude Code 2.0": re.compile(r"Claude Code 2\.0|Code 2\.0</i>"),
    "renamed: Routines are scheduled tasks": re.compile(r"\bRoutines?\b"),
    "retired model: DALL-E": re.compile(r"DALL-E"),
    "superseded: cloud tasks reach connected folders since Oct 6": re.compile(
        r"can't touch your local|can't see your local|desktop-only forever"
        r"|phone will never see it|phone never sees it"
    ),
    "retired feature taught as current: Dispatch": re.compile(
        r"Click <strong>Dispatch|\(Dispatch\)|with Dispatch for|for Dispatch to work"
        r"|Dispatch (?:maintains|includes|lets you)"
    ),
    "renamed 2026-12-04: Workflow 1 is The Morning Review": re.compile(r"6 AM</i> Dispatch|6 AM Dispatch"),
    "old github.io address": re.compile(r"github\.io/cowork-guide"),
    "double-encoded characters": re.compile(r"[\u0080-\u009f]"),
}

# Lines where a stale-looking string is right: titles of other people's
# work and dated history. Adding a line here is a decision, not a fix.
STALE_ALLOWED = [
    re.compile(r"Introducing Cowork"),
    re.compile(r"Get Started with Cowork"),
    re.compile(r"called Cowork"),            # dated history: the mode's old name
    re.compile(r"Cowork OS setup prompt"),   # Paul J Lipsky's name for his method
    re.compile(r"Claude Cowork Guide: 50\+ Tested Tips"),
    re.compile(r"Anthropic's Opus 5 guidance"),  # cites the guidance as published
    re.compile(r"Claude Cowork Plugins: What They Are"),
    re.compile(r"Chat / Cowork"),            # the switch on the earlier app
    re.compile(r"SAG-ROLLOUT"),              # generated rollout notice
    re.compile(r"earned one badge"),         # Nov 6, 2026 memory study: models as tested
    re.compile(r"Told to record only failures"),  # same study
    re.compile(r"GPT-5 mini, Claude Haiku 4\.5 and Gemini 3 Flash"),  # 2026 Wharton persuasion study: models as tested
    re.compile(r"level of Fable 5\.1, then the top model"),  # Opus 5.5 launch claim, as dated
    re.compile(r"A note on the name"),       # says why the guide dropped "2.0"
    re.compile(r"called these Routines"),    # dated history: the old name
    re.compile(r"Older guides name DALL-E 3"),  # says the model is gone
]

GUIDE_COUNT_RE = re.compile(
    r"\b(\d+|" + "|".join(NUMBER_WORDS) + r")\s+guides\b", re.I)
RAMP_CARD_RE = re.compile(
    r'<a href="([^"]+)" class="ramp-card[^"]*">(.*?)</a>', re.S)
SECTION_COUNT_RE = re.compile(r"<span>(\d+) sections</span>")
ACCORDION_RE = re.compile(r'<div class="accordion" id=')
ID_RE = re.compile(r'\bid="([^"]+)"')
HREF_RE = re.compile(r'\bhref="([^"]+)"')
OG_IMAGE_RE = re.compile(r'<meta property="og:image" content="([^"]+)"')
SITEMAP_LOC_RE = re.compile(r"<loc>([^<]+)</loc>")

FREE_RE = re.compile(r"\bfree\b", re.I)
BANNED_WORDS_RE = re.compile(
    r"\b(delve|leverage|utilize|facilitate|robust|seamless|paramount|"
    r"multifaceted|holistic|ever-evolving|pivotal|crucial|furthermore|"
    r"moreover|additionally)\b", re.I)


class Finding(NamedTuple):
    level: str
    where: str
    message: str


def site_pages():
    return [g.file for g in GUIDES] + EXTRA_PAGES


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def blank(match):
    """Replace a block with its own newlines so line numbers survive."""
    return "\n" * match.group(0).count("\n")


def authored_lines(src):
    """The hand-written source, line by line, generated nav blanked out."""
    return NAV_BLOCK_RE.sub(blank, src).split("\n")


def visible_lines(src):
    """Reader-visible text per line: no nav, scripts, styles or tags."""
    text = NON_TEXT_RE.sub(blank, NAV_BLOCK_RE.sub(blank, src))
    return [TAG_RE.sub(" ", line) for line in text.split("\n")]


def excerpt(line, match):
    start = max(0, match.start() - 30)
    return line[start:match.end() + 30].strip()


def check_stale_strings(page, src):
    findings = []
    for number, line in enumerate(authored_lines(src), 1):
        if any(allowed.search(line) for allowed in STALE_ALLOWED):
            continue
        for label, pattern in STALE_RULES.items():
            match = pattern.search(line)
            if match:
                findings.append(Finding(
                    FAIL, f"{page}:{number}", f"{label}: …{excerpt(line, match)}…"))
    return findings


def stated_count(text):
    lowered = text.lower()
    return NUMBER_WORDS.index(lowered) if lowered in NUMBER_WORDS else int(text)


def check_guide_counts(name, src):
    findings = []
    for number, line in enumerate(src.split("\n"), 1):
        for match in GUIDE_COUNT_RE.finditer(line):
            if stated_count(match.group(1)) != len(GUIDES):
                findings.append(Finding(
                    FAIL, f"{name}:{number}",
                    f'says "{match.group(0)}"; the path has {len(GUIDES)}'))
    return findings


def check_ramp_cards(home_src):
    """Homepage cards: one per guide, in path order, true section counts."""
    findings = []
    cards = [card for card in RAMP_CARD_RE.findall(home_src) if is_local(card[0])]
    order = [href for href, _body in cards]
    if order != [g.file for g in GUIDES]:
        findings.append(Finding(
            FAIL, HOME_PAGE, f"ramp cards {order} do not match the path order"))
    for href, body in cards:
        stated = SECTION_COUNT_RE.search(body)
        actual = len(ACCORDION_RE.findall(read(href))) if (ROOT / href).exists() else 0
        if stated and int(stated.group(1)) != actual:
            findings.append(Finding(
                FAIL, HOME_PAGE,
                f"card for {href} says {stated.group(1)} sections; the page has {actual}"))
    return findings


def link_problem(href, page, ids_by_page):
    """Why a local link is broken, or an empty string when it resolves."""
    target, _, anchor = href.partition("#")
    target = target.split("?")[0] or page
    problem = ""
    if not (ROOT / target).exists():
        problem = f"links to missing file {target}"
    elif anchor and target in ids_by_page and anchor not in ids_by_page[target]:
        problem = f"links to missing anchor {target}#{anchor}"
    return problem


def is_local(href):
    external = re.match(r"[a-z][a-z0-9+.-]*:|//", href, re.I)
    return not external and not href.startswith("/") and href != "#"


def check_links(page, src, ids_by_page):
    findings = []
    for number, line in enumerate(src.split("\n"), 1):
        for href in HREF_RE.findall(line):
            problem = link_problem(href, page, ids_by_page) if is_local(href) else ""
            if problem:
                findings.append(Finding(FAIL, f"{page}:{number}", problem))
    return findings


def check_asset_versions(page, src, nav_builder):
    """Every ?v= on a shared stylesheet or script must match the file now."""
    findings = []
    for match in nav_builder.ASSET_RE.finditer(src):
        name, stamped = match.group(2), (match.group(3) or "")[3:]
        current = nav_builder.asset_version(name)
        if stamped != current:
            findings.append(Finding(FAIL, page, f"{name} is stamped ?v={stamped or 'none'}, file is {current}; run python3 build-nav.py"))
    return findings


def load_builder(filename):
    spec = importlib.util.spec_from_file_location(filename.replace("-", "_").replace(".py", ""), ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_section_stamps(page, src, stamper):
    """Every guide section ends with a current "Checked" stamp."""
    findings = []
    if page in GUIDE_FILES and stamper.stamp_page(page, src) != src:
        findings.append(Finding(FAIL, page, "section stamps missing or stale; run python3 build-stamps.py"))
    return findings


def check_change_sections(sources, stamper):
    """Every section a product change names is a stamped section on a
    guide that change lists. A wrong name would freeze the page's stamps."""
    guide_sources = {page: src for page, src in sources.items()
                     if page in GUIDE_FILES}
    findings = [
        Finding(FAIL, page, f'change "{title}" names section #{section_id}: {reason}')
        for title, page, section_id, reason
        in stamper.stray_change_sections(guide_sources)]
    return findings


def check_cover(page, src, coverer):
    """Every guide's cover carries the page's current date."""
    findings = []
    if page in GUIDE_FILES:
        volume = GUIDE_ORDER.index(page) + 1
        if coverer.cover_page(volume, page, src) != src:
            findings.append(Finding(FAIL, page, "cover is behind the page date; run python3 build-covers.py, "
                                                f"then python3 build-og.py {page}"))
    return findings


def check_og_image(page, src):
    findings = []
    match = OG_IMAGE_RE.search(src)
    if not match:
        findings.append(Finding(FAIL, page, "no og:image tag"))
    elif not (ROOT / match.group(1).replace(SITE_URL, "")).exists():
        findings.append(Finding(FAIL, page, f"og:image file is missing: {match.group(1)}"))
    return findings


def check_sitemap():
    listed = {loc.replace(SITE_URL, "") or HOME_PAGE
              for loc in SITEMAP_LOC_RE.findall(read(SITEMAP_FILE))}
    expected = set(site_pages())
    findings = [Finding(FAIL, SITEMAP_FILE, f"missing {page}")
                for page in sorted(expected - listed)]
    findings += [Finding(FAIL, SITEMAP_FILE, f"lists unknown page {page}")
                 for page in sorted(listed - expected)]
    return findings


def check_search_index():
    spec = importlib.util.spec_from_file_location("index_builder", ROOT / INDEX_BUILDER)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    findings = []
    if builder.render_index() != read(INDEX_FILE):
        findings.append(Finding(
            FAIL, INDEX_FILE, f"out of date; run python3 {INDEX_BUILDER}"))
    entries = json.loads(read(INDEX_FILE))
    malformed = [e for e in entries if not isinstance(e, dict) or not INDEX_FIELDS <= set(e)]
    if malformed:
        findings.append(Finding(
            FAIL, INDEX_FILE, f"{len(malformed)} entries are missing fields search.js reads"))
    indexed = {e["url"] for e in entries if isinstance(e, dict) and "url" in e}
    findings += [Finding(FAIL, INDEX_FILE, f"no entry for {page}")
                 for page in site_pages() if page not in indexed]
    return findings


def check_copy_words(page, src):
    findings = []
    for number, line in enumerate(visible_lines(src), 1):
        match = FREE_RE.search(line)
        if match:
            findings.append(Finding(
                WARN, f"{page}:{number}", f'"free": …{excerpt(line, match)}…'))
        match = BANNED_WORDS_RE.search(line)
        if match and page != WRITING_GUIDE:
            findings.append(Finding(
                WARN, f"{page}:{number}", f"banned word: …{excerpt(line, match)}…"))
    return findings


def check_inbound_links(sources):
    """Pages nothing else links to outside the generated nav."""
    linked = set()
    for page, src in sources.items():
        hrefs = HREF_RE.findall(NAV_BLOCK_RE.sub("", src))
        linked |= {h.partition("#")[0] for h in hrefs if h.partition("#")[0] != page}
    orphans = [p for p in site_pages() if p not in linked and p != HOME_PAGE]
    return [Finding(WARN, page, "no page links here outside the nav") for page in orphans]


def collect():
    sources = {page: read(page) for page in site_pages()}
    ids_by_page = {page: set(ID_RE.findall(src)) for page, src in sources.items()}
    findings = []
    nav_builder = load_builder("build-nav.py")
    stamper = load_builder("build-stamps.py")
    coverer = load_builder("build-covers.py")
    for page, src in sources.items():
        findings += check_asset_versions(page, src, nav_builder)
        findings += check_section_stamps(page, src, stamper)
        findings += check_cover(page, src, coverer)
        findings += check_stale_strings(page, src)
        findings += check_guide_counts(page, src)
        findings += check_links(page, src, ids_by_page)
        findings += check_og_image(page, src)
        findings += check_copy_words(page, src)
    for name in (SEARCH_SCRIPT, INDEX_FILE):
        findings += check_guide_counts(name, read(name))
    findings += [Finding(problem.level, problem.where, problem.message) for problem in
                 citation_lint.check(sources, GUIDE_FILES, CITATIONS, date.today().isoformat())]
    findings += check_ramp_cards(sources[HOME_PAGE])
    findings += check_sitemap()
    findings += check_search_index()
    findings += check_inbound_links(sources)
    findings += check_change_sections(sources, stamper)
    return findings


def main():
    findings = collect()
    for level in (FAIL, WARN):
        for finding in (f for f in findings if f.level == level):
            print(f"{finding.level}  {finding.where:<38} {finding.message}")
    fails = sum(1 for f in findings if f.level == FAIL)
    warns = len(findings) - fails
    print(f"\n{fails} failing, {warns} to review.")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
