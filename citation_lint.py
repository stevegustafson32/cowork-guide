"""Lint for the citation ledger (site_data.CITATIONS).

A research figure on a guide has to trace to a source someone read. Three
failures and one warning:

  FAIL  a page no longer holds a figure its ledger entry quotes (the text
        drifted, or the figure was corrected on one side only)
  FAIL  a page quotes a ledger source and no longer links to it
  FAIL  a guide section that talks about a study holds a percentage, a
        p-value, a "points" figure, an arXiv id or a DOI that no ledger
        entry for that page lists
  WARN  an entry's source was last read more than 180 days ago

check-stale.py runs these; _freshness/test_freshness.py tests them.
"""

import html
import re
from datetime import date
from typing import NamedTuple

from site_blocks import closing_div

FAIL, WARN = "FAIL", "WARN"
READ_LIMIT_DAYS = 180
SECTION_RE = re.compile(r'<div class="accordion" id="([^"]+)">')
HIDDEN_RE = re.compile(r"<(script|style)\b.*?</\1>", re.S)
TAG_RE = re.compile(r"<[^>]+>")
# Words that mark a section as reporting research.
STUDY_RE = re.compile(
    r"\b(stud(?:y|ies)|papers?|researchers?|arXiv|preprint|et al\.|replicat\w+|"
    r"peer.reviewed|benchmarks?|Wharton|Frontiers in|Transactions on|ICLR|NeurIPS|ACL)\b", re.I)
NUMBER_RE = re.compile(
    r"\d[\d,]*(?:\.\d+)?\s?(?:%|percent\b)"
    r"|\bp\s?[=<>]\s?0?\.\d+"
    r"|\d[\d,]*(?:\.\d+)?(?: percentage)? points\b", re.I)
SOURCE_ID_RE = re.compile(r"arxiv(?:\.org/abs/|:\s?)(\d{4}\.\d{4,5})|doi\.org/(10\.\d{4,9}/[^\s\"'<>)]+)", re.I)
# Not preceded by a digit or separator, so "4%" does not pass as part of "94%".
LISTED_PREFIX = r"(?<![\d.,])"


class Problem(NamedTuple):
    level: str
    where: str
    message: str


def visible(markup):
    """Text a reader sees, on one line, entities decoded."""
    text = " ".join(html.unescape(TAG_RE.sub(" ", markup)).split())
    return text


def page_text(source):
    text = visible(HIDDEN_RE.sub(" ", source))
    return text


def quoted_on(page, citations):
    """Every figure the ledger says this page quotes, lower-cased."""
    figures = [figure.lower() for citation in citations
               for figure in citation.quotes.get(page, ())]
    return figures


def drift(page, source, citations):
    """Ledger figures and source links the page no longer holds."""
    text = page_text(source)
    problems = []
    for citation in citations:
        if page not in citation.quotes:
            continue
        if citation.url not in source:
            problems.append(Problem(FAIL, page, f"quotes {citation.key} and does not link {citation.url}"))
        for figure in citation.quotes[page]:
            if figure not in text:
                problems.append(Problem(
                    FAIL, page, f'ledger figure "{figure}" ({citation.key}) is not on the page; '
                                "re-read the source, then fix the page or site_data.CITATIONS"))
    return problems


def is_listed(token, figures):
    pattern = re.compile(LISTED_PREFIX + re.escape(" ".join(token.lower().split())))
    listed = any(pattern.search(figure) for figure in figures)
    return listed


def unlisted_in_line(page, number, line, figures, source_ids):
    """Problems for one source line inside a section that reports research."""
    text = visible(line)
    problems = [Problem(FAIL, f"{page}:{number}", f'research figure "{token}" has no entry in site_data.CITATIONS')
                for token in NUMBER_RE.findall(text) if not is_listed(token, figures)]
    for match in SOURCE_ID_RE.finditer(line):
        source_id = (match.group(1) or match.group(2)).rstrip(".,")
        if not any(source_id in known for known in source_ids):
            problems.append(Problem(FAIL, f"{page}:{number}", f"cites {source_id}, which has no entry in site_data.CITATIONS"))
    return problems


def unlisted(page, source, citations):
    """Research figures and source ids on a guide that the ledger does not list."""
    figures = quoted_on(page, citations)
    source_ids = [citation.url for citation in citations if page in citation.quotes]
    cleaned = HIDDEN_RE.sub(lambda m: "\n" * m.group(0).count("\n"), source)
    lines = cleaned.splitlines()
    problems = []
    for section in SECTION_RE.finditer(cleaned):
        end = closing_div(cleaned, section.start())
        if not STUDY_RE.search(visible(cleaned[section.start():end])):
            continue
        first = cleaned.count("\n", 0, section.start())
        last = cleaned.count("\n", 0, end)
        for number in range(first, last + 1):
            problems += unlisted_in_line(page, number + 1, lines[number], figures, source_ids)
    unique = list(dict.fromkeys(problems))
    return unique


def stale_reads(citations, today):
    """Entries whose source has not been read in READ_LIMIT_DAYS."""
    problems = []
    for citation in citations:
        age = (date.fromisoformat(today) - date.fromisoformat(citation.read)).days
        if age > READ_LIMIT_DAYS:
            problems.append(Problem(WARN, "site_data.py", f"{citation.key} was last read {citation.read}, "
                                                           f"{age} days ago; re-read it and move the date"))
    return problems


def check(sources, guide_files, citations, today):
    """All ledger problems. `sources` maps page -> HTML."""
    problems = []
    for page, source in sources.items():
        problems += drift(page, source, citations)
        if page in guide_files:
            problems += unlisted(page, source, citations)
    for citation in citations:
        for page in citation.quotes:
            if page not in sources:
                problems.append(Problem(FAIL, "site_data.py", f"{citation.key} names {page}, which is not a page"))
    problems += stale_reads(citations, today)
    return problems
