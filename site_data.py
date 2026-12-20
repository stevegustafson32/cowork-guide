"""Shared site data: the path, the apps, and the dated change log.

build-nav.py, build-search-index.py and check-stale.py all read from here,
so the guide order and the product facts live in one place.
"""

from enum import Enum
from typing import NamedTuple


class Guide(NamedTuple):
    file: str
    title: str
    read_time: str
    is_new: bool


class App(NamedTuple):
    url: str
    name: str
    audience: str
    is_new: bool


class Page(NamedTuple):
    file: str
    label: str
    kind: str


class Change(NamedTuple):
    """One product change.

    `date` is the event date and never moves. `applied` is the day the
    guides were revised for it; empty means they have not been yet.
    `sections` names what the revision touched, as (page, section id)
    pairs. On a page with sections named, only those section stamps move.
    On a page with none named, every section stamp on it moves.
    """
    date: str
    title: str
    body: str
    source: str
    pages: tuple
    applied: str = ""
    sections: tuple = ()


# The path, in reading order. Read times come from the homepage ramp cards.
GUIDES = [
    Guide("prompting.html", "The Prompting Guide", "45 min", False),
    Guide("beginner.html", "Claude Beginner", "35 min", False),
    Guide("level-2.html", "Claude Advanced", "50 min", False),
    Guide("workflows.html", "Claude in Action", "30 min", False),
    Guide("claude-code-2.html", "Claude Code for Non-Coders", "40 min", False),
    Guide("claude-design.html", "Claude Design", "35 min", False),
    Guide("claude-office.html", "Claude in Office", "30 min", False),
    Guide("claude-writing.html", "Claude Writing", "25 min", False),
    Guide("claude-everywhere.html", "Claude Everywhere", "20 min", False),
    Guide("claude-plugins.html", "Claude Plugins", "15 min", True),
]

# Where the last guide's "Next" link goes.
AFTER_PATH = Page("people.html", "People I Learn From", "About")

APPS = [
    App("https://keyroom.stevesaiguide.com", "Keyroom", "Residential real estate", False),
    App("https://boardroom.stevesaiguide.com", "Boardroom", "Commercial real estate", False),
    App("https://toolroom.stevesaiguide.com", "Toolroom", "Builders &amp; GCs", False),
    App("https://righthand.stevesaiguide.com", "Righthand", "Executive assistants", True),
    App("https://students.stevesaiguide.com", "Recall", "Students", True),
]

# Pages that get the nav but sit outside the path. `kind` is the tag a
# search result shows beside the label.
EXTRAS = [
    Page("index.html", "Home", "Home"),
    Page("people.html", "People I Learn From", "About"),
    Page("whats-changed.html", "What Changed", "Updates"),
    Page("using-chatgpt.html", "Using ChatGPT? Start Here", "ChatGPT"),
    Page("claude-or-chatgpt.html", "Claude or ChatGPT? Pick by the Job", "Compare"),
]
# Retired 2026-11-03: the four plugin pages (follow-up-tracker and the three
# linkedin-*) moved to _Archive-Review/retired-plugin-pages-2026-11-03/. Their
# old addresses hold a short noindex notice that is not part of the nav,
# search or sitemap. The CHANGES entries that name them are history; leave them.
EXTRA_PAGES = [page.file for page in EXTRAS]

# For readers on ChatGPT. Listed under the ten guides in the Guides menu
# and the mobile sheet. They are not steps on the path, so no number.
CHATGPT_HEAD = "On ChatGPT"
CHATGPT_PAGES = [
    ("using-chatgpt.html", "Start in Work and Codex"),
    ("claude-or-chatgpt.html", "Claude or ChatGPT?"),
]

GUIDE_KIND = "Guide"


class Cover(NamedTuple):
    """The paper book cover for one guide: the title with its italic phrase
    as HTML, and the one-line subtitle under it. Rendered by build-covers.py
    into each guide hero and by build-og.py into the share image."""
    title_html: str
    subtitle: str


class CheckKind(Enum):
    """What a recorded section check covered."""
    SOURCE = "source"    # every checkable claim was read against its source
    REVISED = "revised"  # the section was edited; its claims were not re-sourced


class Check(NamedTuple):
    """One recorded check of one guide section."""
    date: str
    kind: CheckKind
    sources: str


def sourced(date, sources):
    """A check where every claim was read against the sources named."""
    if not sources.strip():
        raise ValueError(f"a source check dated {date} must name what was opened")
    check = Check(date, CheckKind.SOURCE, sources)
    return check


def revised(date):
    """An edit that did not re-read the section's claims against sources."""
    check = Check(date, CheckKind.REVISED, "")
    return check


# One recorded check per section: (page, section id) -> Check.
# build-stamps.py prints "Checked against sources, <month>" for sourced()
# and "Revised <month>" for revised(), when the check is at least as new as
# the last product change that touched the section (see Change.sections).
# site_blocks.page_date() also reads these
# dates, so a guide's cover and badge move when its sections are worked on.
#
# sourced(date, sources): every checkable claim in the section was read
# against its source that day. `sources` names what was opened; a section
# of advice with no checkable claim says so there. If any claim went
# unchecked, the section is not sourced().
# revised(date): the section was edited for a reason that is not a logged
# product change, and its claims were not all re-read.
SECTION_CHECKS = {
    # November 2026 habits edit ("Say What Done Looks Like"); no source pass.
    ("prompting.html", "enhance-the-output"): revised("2026-11-12"),
    # Batch 2, 2026-12-04. The December 3 pass had stamped Sections 2, 7, 8
    # and 9 as checked and missed errors in all four. Each was re-read with
    # the sources open.
    ("prompting.html", "the-minimum-viable-prompt"): sourced(
        "2026-12-04",
        "Anthropic's prompting best practices (\"Give Claude a role\") and "
        "Section 4's sources. Subtitle no longer says a missing role costs quality."),
    # Two rows added 2026-12-04 from the "Structure prompts with XML tags" and
    # "Long context prompting" parts of Anthropic's page. The rest of the
    # section was last read in the December 3 pass, which named no sources.
    ("prompting.html", "frameworks-that-actually-work"): revised("2026-12-04"),
    ("prompting.html", "what-not-to-do"): sourced(
        "2026-12-04",
        "Anthropic's prompting best practices. Two unsourced lines relabeled "
        "as the author's own."),
    ("prompting.html", "psychological-forcing-functions"): sourced(
        "2026-12-04",
        "Full text of every study the section cites: arXiv 2307.11760, "
        "2409.20303 (and the TMLR version), 2508.00614, 2605.29027, the "
        "Frontiers paper (doi 10.3389/frai.2025.1543603), both Wharton "
        "persuasion pages, Google Cloud's prompt design page (with archived "
        "copies from 2025) and Anthropic's best practices. Fourteen sentences fixed."),
    ("prompting.html", "recursive-iterative-prompting"): sourced(
        "2026-12-04",
        "arXiv 2606.05976, 2602.04288 and 2310.01798 (full text) and "
        "Anthropic's Opus 5 and Fable 5 prompting pages."),
    ("prompting.html", "additional-resources-practice"): sourced(
        "2026-12-04",
        "Every study row read against the section that cites it. DreamHost "
        "post read in full and relabeled."),
    # December 3 rewrite to Steve's ruling (sentence length, cadence, avoided
    # words). The rules are the author's own; no source pass was recorded.
    ("claude-writing.html", "six-laws"): revised("2026-12-03"),
    ("claude-writing.html", "sniff-tests"): revised("2026-12-03"),
    ("claude-writing.html", "cheat-sheet"): revised("2026-12-03"),
    ("level-2.html", "computer-use-desktop-control"): revised("2026-12-09"),
    ("level-2.html", "dispatch-amp-mobile-control"): sourced(
        "2026-12-12",
        "Re-read against Anthropic's Dispatch retirement changelog entry and "
        "its Dispatch, surfaces, computer use and memory help pages."),
    ("claude-everywhere.html", "one-way-mirror"): sourced(
        "2026-12-03",
        "Rewritten for the October 6 cloud change from Anthropic's Dispatch "
        "and surfaces help pages."),
    ("claude-everywhere.html", "cloud-vs-local"): sourced(
        "2026-12-03",
        "Rewritten for the October 6 cloud change from Anthropic's Dispatch "
        "and surfaces help pages."),
    ("claude-everywhere.html", "limits"): sourced(
        "2026-12-03",
        "Rewritten for the October 6 cloud change from Anthropic's Dispatch "
        "and surfaces help pages."),
    ("claude-everywhere.html", "connectors-bridge"): sourced(
        "2026-12-04",
        "Anthropic's Google Workspace connectors help page; file-format box "
        "against Google's and Dropbox's preview lists."),
    ("workflows.html", "the-6-am-dispatch"): sourced(
        "2026-12-04",
        "Rebuilt on a Google Drive folder from Anthropic's Google Workspace "
        "connectors, file creation and surfaces help pages."),
    ("prompting.html", "stop-googling-start-prompting"): sourced(
        "2026-12-04",
        "Anthropic's prompting best practices and Wispr Flow's site and help "
        "page. No edit."),
    ("prompting.html", "enhance-the-role"): sourced(
        "2026-12-04",
        "arXiv:2512.05858 (full text), the ACL Anthology record for Zheng et "
        "al. and Anthropic's prompting best practices. Three sentences fixed."),
    # Rewritten 2026-12-09 for the outside check's five findings. What was
    # not opened in full is named as such.
    ("prompting.html", "prompt-injection"): sourced(
        "2026-12-09",
        "OWASP LLM01:2026 in full; Microsoft's 2026-01-23 security post; "
        "Anthropic's Claude in Chrome GA post, auto-mode article, Claude Code "
        "permission-modes and permissions docs and Agent Skills overview; the "
        "Claude Help Center pages on Cowork and on memory; Anthropic's "
        "September 2026 threat report; the NCBE article on ABA Formal Opinion "
        "512 (the opinion itself not opened). Search excerpt only for AICPA "
        "rule 1.700.001."),
    ("prompting.html", "enhance-the-task"): sourced(
        "2026-12-04",
        "No product claims. Advice re-read against Anthropic's prompting best "
        "practices (\"Be clear and direct\"). No edit."),
    ("prompting.html", "context-engineering"): sourced(
        "2026-12-07",
        "The one checkable claim (CLAUDE.md loads before the prompt) against "
        "Claude Code's memory docs (\"loaded at launch\"). The rest is advice."),
    ("prompting.html", "one-page-cheat-sheet"): sourced(
        "2026-12-09",
        "The Security box against Section 11's sources (checked the same day): "
        "OWASP LLM01:2026, the Claude Help Center pages on Cowork and on memory, "
        "Anthropic's Claude in Chrome GA post and auto-mode article. The stakes "
        "line rests on Section 8's studies (checked 2026-12-04). The rest is advice."),
    # One paragraph re-read against the permission-modes docs, not the section.
    ("claude-code-2.html", "your-first-task-plan-mode-walkthrough"): revised("2026-12-09"),
    ("claude-code-2.html", "five-reasons-it-s-not-scary-anymore"): revised("2026-12-09"),
    # Not a guide, so no section stamp prints. Recorded so the page date
    # and the audit trail say what was opened.
    ("using-chatgpt.html", "dictionary"): sourced(
        "2026-12-12",
        "OpenAI pages read 2026-12-12. Help Center: Data controls (7730893), "
        "ChatGPT Work and Codex (20001275), Using Codex with your ChatGPT plan "
        "(11369540), Plugins (20001256), Skills (20001066), Projects (10169521), "
        "Memory (8590148), Scheduled tasks (10291617), ChatGPT for Excel and "
        "Google Sheets (20001063). Developer docs: Codex Cloud environments. "
        "Written from the pages, not from use of Work."),
    ("claude-or-chatgpt.html", "jobs"): sourced(
        "2026-12-12",
        "OpenAI pages as for using-chatgpt.html, read 2026-12-12. Anthropic: "
        "code.claude.com/docs/en/routines and /desktop-scheduled-tasks, read "
        "2026-12-09. Other Claude facts restate this site's guides."),
    ("claude-writing.html", "the-tells"): revised("2026-12-10"),
    ("workflows.html", "the-essential-three-scheduled-tasks-starter"): revised("2026-12-09"),
    # Freshness run, 2026-12-20. One sentence changed from Anthropic's plugins
    # help page ("available on all plans"); the rest of the section not re-read.
    ("claude-plugins.html", "what-a-plugin-is"): revised("2026-12-20"),
    # Audit, 2026-12-20. The section is a table of the author's substitutions
    # and one instruction to Claude.
    ("claude-writing.html", "swap-list"): sourced(
        "2026-12-20",
        "No checkable claims: the swaps are the author's own advice. Nothing "
        "to open."),
    ("beginner.html", "set-your-privacy"): sourced(
        "2026-12-04",
        "Four Anthropic Privacy Center pages read in full: changing the "
        "model-improvement setting, training on personal plans, how long data "
        "is stored, training on work plans."),
}

# Sections a reader or an outside check reported a problem in:
# (page, section id) -> the day it was reported. audit_queue.py puts these
# first. A flag clears itself once the section has a sourced() check dated
# after it, so delete nothing by hand. A check made the same day does not
# clear it: a same-day report came after that check.
AUDIT_FLAGS = {
    # A reader's review, 2026-12-04: four lines in Step 1 state findings with
    # no source, and Steps 2, 3, 5 and 6 have never had a source check.
    ("claude-writing.html", "the-tells"): "2026-12-04",
    ("claude-writing.html", "banned-list"): "2026-12-04",
    ("claude-writing.html", "swap-list"): "2026-12-04",
    ("claude-writing.html", "teach-your-voice"): "2026-12-04",
    ("claude-writing.html", "writing-rules-file"): "2026-12-04",
    # Review of the 2026-12-07 freshness request. Section 11: "In January
    # 2026, Microsoft documented" an attack has no source that opens.
    ("prompting.html", "prompt-injection"): "2026-12-07",
    # Outside check, 2026-12-07 (the dry run). A different vendor's model
    # read Prompting and Writing; each finding was re-read against its source
    # and the rulings are in the pull request that added these. Section 11
    # above carries the four safety findings.
    ("prompting.html", "stop-googling-start-prompting"): "2026-12-07",
    ("prompting.html", "enhance-the-role"): "2026-12-07",
    ("prompting.html", "enhance-the-output"): "2026-12-07",
    ("prompting.html", "psychological-forcing-functions"): "2026-12-07",
    ("prompting.html", "recursive-iterative-prompting"): "2026-12-07",
    ("prompting.html", "one-page-cheat-sheet"): "2026-12-07",
    ("claude-writing.html", "cheat-sheet"): "2026-12-07",
}

class Citation(NamedTuple):
    """One study or source a guide quotes numbers from.

    `quotes` maps each page to the figures it quotes, written as they
    appear in the page's text. `read` is the day someone last read the
    source itself against those figures; an abstract or a summary does not
    count. check-stale.py fails when a quoted figure leaves its page, when
    a page drops the link to `url`, and when a research figure sits on a
    guide with no entry here.
    """
    key: str
    url: str
    read: str
    quotes: dict


PROMPTING = "prompting.html"
ADVANCED = "level-2.html"

# The citation ledger. Add the entry in the same change that adds the
# figure to a page, after reading the source. To correct a figure, read the
# source again, change the page and this list together, and move `read`.
# A study's own date never moves; `read` is ours.
CITATIONS = [
    Citation(
        "anthropic-long-context",
        "https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices",
        "2026-12-07",
        {PROMPTING: ("up to 30%",)},
    ),
    Citation(
        "wharton-chain-of-thought-2025",
        "https://arxiv.org/abs/2506.07142",
        "2026-12-03",
        {PROMPTING: ()},
    ),
    Citation(
        "wharton-expert-personas-2025",
        "https://arxiv.org/abs/2512.05858",
        "2026-12-04",
        {PROMPTING: ("six models", "198 GPQA Diamond questions", "300 MMLU-Pro questions",
                     "25 times per prompt", "nine statistically significant drops")},
    ),
    Citation(
        "zheng-personas-2024",
        "https://arxiv.org/abs/2311.10054",
        "2026-12-04",
        {PROMPTING: ()},
    ),
    Citation(
        "emotionprompt-2023",
        "https://arxiv.org/abs/2307.11760",
        "2026-12-04",
        {PROMPTING: ("up to 115%", "eleven emotional phrases")},
    ),
    Citation(
        "vaugrante-replication-2025",
        "https://arxiv.org/abs/2409.20303",
        "2026-12-04",
        {PROMPTING: ("2.58%", "+1%", "p = .74", "Six models", "Seven hundred fifty hand-checked questions")},
    ),
    Citation(
        "wharton-tips-and-threats-2025",
        "https://arxiv.org/abs/2508.00614",
        "2026-12-04",
        {PROMPTING: ("6.0 points", "6.1 points", "27.5 points", "36 points up", "35 points down")},
    ),
    Citation(
        "zurich-politeness-2025",
        "https://doi.org/10.3389/frai.2025.1543603",
        "2026-12-04",
        {PROMPTING: ("19,800", "94% of the time", "A neutral request, 77%", "A rude one, 28%",
                     "it was 28%", "96%, 96% and 94%",
                     "100% polite, 99% neutral and 94% impolite", "p = 0.32",
                     "100% on all three")},
    ),
    Citation(
        "wharton-persuasion-2025",
        "https://gail.wharton.upenn.edu/research-and-insights/persuading-llms-initial-study/",
        "2026-12-04",
        {PROMPTING: ("28,000 conversations", "33.3% to 72.0%")},
    ),
    Citation(
        "wharton-persuasion-2026",
        "https://gail.wharton.upenn.edu/research-and-insights/persuading-llms-objectionable-requests/",
        "2026-12-04",
        {PROMPTING: ("126,000 conversations", "35.3% to 51.3%")},
    ),
    Citation(
        "mind-your-tone-2026",
        "https://arxiv.org/abs/2605.29027",
        "2026-12-04",
        {PROMPTING: ("seven tones on four models", "10.35 points", "12.5 points")},
    ),
    Citation(
        "self-correction-illusion-2026",
        "https://arxiv.org/abs/2606.05976",
        "2026-12-04",
        {PROMPTING: ("23 to 93 percentage points", "0% to 87%", "two of the twelve settings",
                     "70% to 57%", "scored 100%", "57 trials")},
    ),
    Citation(
        "contextual-drag-2026",
        "https://arxiv.org/abs/2602.04288",
        "2026-12-04",
        {PROMPTING: ("10 to 20 percent", "11 models", "8 reasoning tasks")},
    ),
    Citation(
        "huang-self-correction-2024",
        "https://arxiv.org/abs/2310.01798",
        "2026-12-04",
        {PROMPTING: ("6.5 points", "95.5, then 91.5, then 89.0")},
    ),
    Citation(
        "anthropic-agent-memory-2026",
        "https://www.anthropic.com/research/components-of-agent-memory",
        "2026-11-12",
        {ADVANCED: ("0.655", "0.838", "0.644 to 0.833", "413 memory files", "225 folders",
                    "one badge", "earned four")},
    ),
]

# Keyed by guide file. Volume number is the guide's position in GUIDES.
COVERS = {
    "prompting.html": Cover("The <i>Prompting</i> Guide", "From search bar to strategic partner. Stop Googling. Start engineering."),
    "beginner.html": Cover("Claude <i>Beginner</i>", "Your first week. The files that turn a chatbot into a partner."),
    "level-2.html": Cover("Claude <i>Advanced</i>", "Skills, plugins, agents, and Claude as your operating system."),
    "workflows.html": Cover("Claude <i>in Action</i>", "Eight workflows for the work that repeats. Copy them."),
    "claude-code-2.html": Cover("Claude <i>Code</i>", "For people who do not write code."),
    "claude-design.html": Cover("Claude <i>Design</i>", "Decks, sites, and one-pagers that look finished."),
    "claude-office.html": Cover("Claude <i>in Office</i>", "Excel, PowerPoint, and PDF, worked on inside the file."),
    "claude-writing.html": Cover("Claude <i>Writing</i>", "Sound like you, not like a model."),
    "claude-everywhere.html": Cover("Claude <i>Everywhere</i>", "Real work on your phone, the web, and the cloud."),
    "claude-plugins.html": Cover("Claude <i>Plugins</i>", "What to install, what to skip, and how to tell."),
}

NUMBER_WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven",
                "eight", "nine", "ten", "eleven", "twelve")


def count_word(n):
    """Spell a small count the way the site copy does ("nine guides")."""
    return NUMBER_WORDS[n]


def change_id(change):
    """Anchor for one change-log entry; stable because the date never moves."""
    slug = "".join(ch if ch.isalnum() else "-" for ch in change.title.lower())
    return f"c-{change.date}-" + "-".join(part for part in slug.split("-") if part)


# Last full edition before the change log began. Pages no change has
# touched since keep this date on their stamp.
BASE_EDITION = "2026-08-18"
CHANGELOG_PAGE = "whats-changed.html"
MERGE_ANCHOR = "c-2026-09-16-cowork-and-chat-are-one-claude"

# Shown only while Anthropic's merge of Cowork into Claude is still rolling
# out, for readers whose app has the old Chat / Cowork switch. When the
# rollout ends, set both values to "" and rebuild; every page drops them.
ROLLOUT = {
    "full": (
        '<div class="info-box tip sag-rollout">'
        "<strong>Two versions of the app are in use right now.</strong> "
        "Anthropic began merging Cowork into Claude on September 16, 2026, "
        "starting with Pro and Max plans. Look at the box where you type. "
        "If it shows a <strong>Chat / Cowork</strong> switch, you have the "
        "earlier version: pick <strong>Cowork</strong> before you send any "
        "task that works with files. If there is no switch, you have the "
        "merged app and can skip that step. Everything else in this guide is "
        f'the same on both. <a href="{CHANGELOG_PAGE}#{MERGE_ANCHOR}">What changed</a>.'
        "</div>"
    ),
    "line": (
        '<p class="sag-rollout">Message box shows a Chat / Cowork switch? '
        "Pick <strong>Cowork</strong> for this. "
        f'<a href="{CHANGELOG_PAGE}#{MERGE_ANCHOR}">Why</a>.</p>'
    ),
}

# Cloudflare Web Analytics site token. Empty means no beacon is written.
ANALYTICS_TOKEN = ""

# Product changes since the August 2026 edition, oldest first. Every entry
# was read on the source page on 2026-10-04. Wording stays close to the
# source; anything the source does not say is left out.
# Entries added 2026-12-03 were read that day on claude.com/changelog (the
# listing text) and on the help or blog page each one links to. An entry
# with no `applied` date is logged but the guides have not been revised
# for it yet; the page shows "Guide updates in progress."
# Entries added 2026-12-04 by the freshness run were read that day on each
# entry's own change-log page. Empty `pages` with an `applied` date means
# the guides needed no edit; the page shows "No guide change needed."
CHANGES = [
    Change(
        "2026-08-25",
        "Memory works across chat and Cowork",
        "Memory now carries between chat and Cowork in the cloud. You can edit "
        "or delete Topics in Settings > Memory. On by default for Free, Pro and "
        "Max; off by default for Team and Enterprise.",
        "https://support.claude.com/en/articles/12138966-release-notes",
        ("level-2.html", "beginner.html"),
        "2026-10-04",
    ),
    Change(
        "2026-08-26",
        "Claude in Chrome is generally available",
        "On every paid plan. Chrome only: no other Chromium browsers, no mobile. "
        "Claude now approves actions it judges safe on its own, using the same "
        "mechanism as auto mode in Claude Code; you can switch back to manual "
        "approval in settings. A classifier checks each action against what you "
        "asked for and blocks mismatches.",
        "https://claude.com/blog/claude-in-chrome-generally-available",
        ("level-2.html", "claude-everywhere.html", "beginner.html", "prompting.html"),
        "2026-10-05",
    ),
    Change(
        "2026-08-26",
        "The desktop app has its own browser",
        "A browser opens in the side panel when a task needs a website. It is "
        "Claude's browser, separate from yours; you bring logins over site by "
        "site, and banking, email and single sign-on sites are excluded unless "
        "you include them. Pro, Max and Team. If you already use Claude in "
        "Chrome, that stays the default.",
        "https://claude.com/blog/cowork-built-in-browser",
        ("level-2.html", "claude-everywhere.html"),
        "2026-10-05",
    ),
    Change(
        "2026-08-26",
        "Compliance API covers Cowork and Claude Code",
        "Anthropic's Compliance API now covers Cowork across the desktop app, web "
        "and mobile, and Claude Code in the CLI and desktop app, for Claude "
        "Enterprise. An August 26 update calls that coverage generally available, "
        "with Microsoft 365 add-ins in beta; the body of the same post still says "
        "beta. Not covered: Claude Code on the web, Claude Code through the "
        "Claude Platform, or sessions on Amazon Bedrock, Google Cloud's Vertex AI "
        "or Microsoft Foundry.",
        "https://claude.com/blog/compliance-api-cowork-and-claude-code",
        ("level-2.html",),
        "2026-12-03",
    ),
    Change(
        "2026-09-01",
        "Claude Fable 5.1",
        "Replaces Fable 5 as the most capable model. Anthropic's model page "
        "dates it September 2026; the app release notes say September 1.",
        "https://www.anthropic.com/claude-fable-and-mythos-5-1",
        ("beginner.html", "prompting.html"),
        "2026-10-04",
    ),
    Change(
        "2026-09-15",
        "Claude for Small Business adds 43 workflows",
        "The plugin now ships 43 workflows and 27 new integrations, including "
        "Monday Brief, Speed to Lead, Proposal Builder, Social Content Engine "
        "and Close the Month. Every workflow starts in approval mode. Available "
        "on every paid plan.",
        "https://claude.com/blog/claude-for-small-business-launches-new-workflows-integrations-and-training-programs",
        ("workflows.html",),
        "2026-10-05",
    ),
    Change(
        "2026-09-16",
        "Cowork and chat are one Claude",
        "You no longer choose between Chat and Cowork before starting; what "
        "Cowork could do is available from any conversation. Local folders, the "
        "built-in browser and computer use still need Claude Desktop. The "
        "permission setting in the message box is Manual (asks before actions, "
        "except connector tools set to Always allow) or Auto. Manual was the "
        "starting mode at launch; Auto is the "
        "standard now on Pro, Max, Ultra and Team plans (see October 22). "
        "Cowork's Global instructions are now "
        "Instructions for Claude in Settings > General. Existing tasks, "
        "projects, connectors and skills carry over. Rolling out to Pro and "
        "Max first; Team and Free follow; Enterprise gets 30 days' notice. "
        "Anthropic made it generally available on Enterprise on October 23 "
        "and on Team on November 12. "
        "Claude Docs and Claude Slides launched in beta on paid plans, and "
        "Claude Design works inside any conversation.",
        "https://claude.com/blog/cowork-is-now-claude",
        ("beginner.html", "level-2.html", "claude-everywhere.html", "claude-code-2.html",
         "claude-design.html", "claude-office.html", "claude-writing.html",
         "prompting.html", "workflows.html", "index.html", "people.html",
         "follow-up-tracker.html", "linkedin-audience-simulator.html",
         "linkedin-content-engine.html", "linkedin-feed-tracker.html"),
        "2026-10-04",
    ),
    Change(
        "2026-09-22",
        "Claude Opus 5.5",
        "Replaces Opus 5. Anthropic says it performs at the level of Fable 5.1 "
        "on most work at a lower price than Opus 5. Five-hour usage limits went "
        "up on Pro, Max and Team.",
        "https://www.anthropic.com/claude-opus-5-5",
        ("beginner.html", "claude-design.html", "prompting.html"),
        "2026-10-04",
    ),
    Change(
        "2026-09-23",
        "Claude Marketplace",
        "One place to find plugins and connectors (more than 2,000), "
        "Claude-powered products from partners, and service partners.",
        "https://claude.com/blog/claude-marketplace",
        ("beginner.html", "level-2.html", "claude-plugins.html"),
        "2026-10-04",
    ),
    Change(
        "2026-09-25",
        "Plugin directory submission portal",
        "Developers on paid plans can submit a plugin (a GitHub repo of skills, "
        "connectors or both) to the Claude directory. Each submission is "
        "validated and safety-scanned, then reviewed. Published plugins get "
        "install and search analytics.",
        "https://claude.com/blog/build-plugins-for-claude",
        ("level-2.html", "claude-plugins.html"),
        "2026-10-04",
    ),
    Change(
        "2026-09-28",
        "Claude Sonnet 5.5",
        "Replaces Sonnet 5 as the faster, lower-cost complement to Opus 5.5. "
        "Anthropic positions it for well-scoped everyday tasks and polished "
        "documents, with Opus 5.5 stronger on complex, open-ended work.",
        "https://www.anthropic.com/claude-sonnet-5-5",
        ("beginner.html",),
        "2026-10-04",
    ),
    Change(
        "2026-09-28",
        "Claude Code starts in auto mode",
        "From version 2.1.283, interactive terminal and VS Code sessions start "
        "in auto mode, where a classifier reviews each action instead of you. "
        "Plan Mode is still there; it is no longer where a new session begins. "
        "Pick it from the mode indicator, or start a message with /plan.",
        "https://code.claude.com/docs/en/permission-modes",
        ("claude-code-2.html", "prompting.html"),
        "2026-10-05",
    ),
    Change(
        "2026-10-01",
        "Claude Code mods",
        "Small TypeScript functions, shipped inside plugins, that change how "
        "Claude Code works. Anthropic says they run with the same access to "
        "your machine as Claude Code itself, are not sandboxed, and should be "
        "installed only from sources you trust.",
        "https://claude.com/blog/claude-code-mods",
        ("claude-code-2.html", "claude-plugins.html"),
        "2026-10-05",
    ),
    Change(
        "2026-10-06",
        "Every new task runs in the cloud on Pro, Max and Ultra",
        "New tasks on Pro, Max and Ultra plans run on Anthropic's servers on every "
        "screen, and the setting that kept work on your own computer was removed. "
        "Folders stay on your computer: Claude reaches the ones you have connected "
        "through the desktop app, only while it is open. Team and Enterprise can "
        "still run tasks locally.",
        "https://support.claude.com/en/articles/15520349-use-claude-cowork-on-web-desktop-and-mobile",
        ("claude-everywhere.html", "workflows.html", "beginner.html", "level-2.html"),
        "2026-12-03",
    ),
    Change(
        "2026-10-06",
        "Claude inside Google Docs, Sheets and Slides",
        "The Claude for Google Workspace add-on is in public beta on all paid "
        "plans. It opens Claude in a sidebar next to your doc, sheet or deck, where "
        "Claude reads the open file and makes changes in it. In the default Ask "
        "before edits mode, each change waits for your approval. New Google Docs, "
        "Sheets and Slides connectors, also in beta, work the other way: start in "
        "Claude, and it creates and edits your Google files from the chat.",
        "https://claude.com/changelog/claude-for-google-workspace-beta",
        ("claude-office.html",),
    ),
    Change(
        "2026-10-07",
        "Claude Haiku 5.5",
        "Anthropic's cheapest and fastest model. It costs around 75% less to run "
        "than Claude Haiku 4.5, and replaced it in the model selector for Free, "
        "Pro and Max on October 29.",
        "https://claude.com/changelog/claude-haiku-5-5",
        ("beginner.html",),
        "2026-12-03",
    ),
    Change(
        "2026-10-08",
        "Claude Dashboards and Claude Motion",
        "Both in beta. Dashboards connects to a data platform (Amazon Redshift, "
        "BigQuery, ClickHouse, Databricks, Snowflake) or a connector such as "
        "Salesforce, answers a plain-language question with a dashboard that "
        "stays current, and shows the query behind every chart. Paid plans. "
        "Motion builds an animation as code from your text, charts, shapes and "
        "images, with no generated footage and no AI-generated people, and "
        "exports MP4. Team and Enterprise only. Docs, Slides and Design are out "
        "of beta on every plan, including Free. The standalone claude.ai/design "
        "site closes December 14; migrate design systems from the Artifacts page.",
        "https://claude.com/resources/articles/dashboards-and-motion",
        ("claude-design.html", "workflows.html", "claude-office.html", "level-2.html"),
        "2026-10-14",
    ),
    Change(
        "2026-10-08",
        "Claude Docs, Slides and Design are out of beta",
        "Claude Docs, Claude Slides and Claude Design are out of beta and available "
        "on every plan, including Free. You can share with people outside your "
        "organization if your admin allows it. On Enterprise, Anthropic set the "
        "three to turn on by default on October 15.",
        "https://claude.com/changelog/docs-slides-design-out-of-beta",
        (),
        "2026-12-04",
    ),
    Change(
        "2026-10-22",
        "Auto becomes the starting approval mode in the Claude app",
        "Anthropic said on October 22, in an update to its article on auto "
        "mode in Claude Code, that Auto would roll out the next week as the "
        "default for new sessions in most Claude apps on Pro, Max and Team "
        "plans. Auto is now the standard starting mode in the message box on "
        "Pro, Max, Ultra and Team plans. Anthropic's help page lists it as "
        "still rolling out, and on Team an admin decides whether Auto is "
        "offered and whether new tasks start in it, so look at the selector "
        "to see where yours starts. Manual is the default on Enterprise, "
        "except in the Chrome "
        "side panel. If you last chose Manual in a browser or app, new "
        "conversations there keep starting in Manual. In Auto an automated "
        "check reviews actions instead of you. A connector tool set to "
        "Always allow runs without that check unless its connector marks it "
        "destructive, and it runs without asking in Manual too.",
        "https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork",
        ("prompting.html", "claude-plugins.html", "workflows.html"),
        "2026-12-09",
        (("prompting.html", "prompt-injection"),
         ("prompting.html", "one-page-cheat-sheet"),
         ("claude-plugins.html", "five-minute-check"),
         ("workflows.html", "meeting-follow-up-engine"),
         ("workflows.html", "the-6-am-dispatch")),
    ),
    Change(
        "2026-10-30",
        "The Max 20x plan is now called Ultra",
        "Max 20x moved to Ultra automatically with no price change. The Max plan "
        "includes five times Pro's usage.",
        "https://claude.com/changelog/ultra-plan",
        ("beginner.html", "claude-code-2.html"),
        "2026-12-03",
    ),
    Change(
        "2026-11-02",
        "Connect a personal Microsoft account",
        "You can connect your own Outlook.com, Hotmail, Live or MSN account to "
        "Claude on Free, Pro, Max and Ultra plans, with no admin. Claude can then "
        "search your mail and files, draft and send email, manage your calendar, "
        "and create or update files in OneDrive. On the web, add the Microsoft 365 "
        "connector and choose Personal account. A personal account does not include "
        "SharePoint, Teams, shared mailboxes or inbox rules.",
        "https://claude.com/changelog/microsoft-365-personal-accounts",
        (),
        "2026-12-04",
    ),
    Change(
        "2026-11-06",
        "Anthropic measures what memory is worth",
        "Research, not a product change, but it changes the advice. On a long "
        "database task Opus 5.5 scored 0.655 without memory and 0.838 with it; "
        "Sonnet 5.5 went from 0.644 to 0.833. In a Pokemon Red test, Sonnet 3.7 "
        "wrote 413 memory files across 225 folders and earned one badge; Fable 5 "
        "kept about ten files and earned four. The top layer of memory has to "
        "stay small, and rules about what to save can cost much of the gain. "
        "The guides now teach a monthly memory audit and keeping each client's "
        "Project out of account memory.",
        "https://www.anthropic.com/research/components-of-agent-memory",
        ("level-2.html", "beginner.html"),
        "2026-11-12",
    ),
    Change(
        "2026-11-09",
        "Claude Fable 5.2",
        "For the hardest, longest-running technical work. Anthropic says it is up "
        "to 30% faster than Claude Fable 5.1 and 20% cheaper.",
        "https://claude.com/changelog/claude-fable-5-2-and-mythos-5-2",
        ("beginner.html",),
        "2026-12-03",
    ),
    Change(
        "2026-11-10",
        "Claude Dashboards becomes Claude Data",
        "Claude Dashboards is generally available under a new name, Claude Data. "
        "It adds data stories, certified queries, live sharing, design systems, "
        "caching and tracked changes. Certified queries and live sharing "
        "launched in beta and became generally available on Team and Enterprise "
        "plans on December 17.",
        "https://claude.com/changelog/claude-data-generally-available",
        ("workflows.html", "claude-office.html", "claude-design.html", "level-2.html"),
        "2026-12-03",
    ),
    Change(
        "2026-11-10",
        "Claude Sheets and Claude Whiteboards",
        "Both in beta. Sheets builds a spreadsheet from a prompt, with tabs and "
        "formulas, that you, your team and Claude edit together. Whiteboards is "
        "one shared board for brainstorming with your team and Claude, which you "
        "can turn into a doc or a deck.",
        "https://claude.com/changelog/claude-sheets-beta",
        ("claude-office.html",),
    ),
    Change(
        "2026-11-10",
        "Connectors can open the whole tool in Claude",
        "Where a connector supports it, you can open the whole tool in Claude, "
        "beside your conversation or in full screen, instead of a small live view. "
        "Ask Claude to change a page, row or file you have open, and the change "
        "appears in the tool; you approve those actions the same way you approve a "
        "connector's. You can pin the tools you use most to your sidebar and the + "
        "menu. It is rolling out on the web and in the desktop app on all plans, "
        "once your account has the new Claude that brings chat and Cowork together.",
        "https://claude.com/changelog/interactive-connectors-full-tool",
        (),
        "2026-12-04",
    ),
    Change(
        "2026-11-12",
        "Claude Meetings",
        "In beta. Add Claude to a Google Meet call and it writes notes, answers "
        "questions and builds docs live with your team.",
        "https://claude.com/changelog/claude-meetings-beta",
        ("workflows.html",),
    ),
    Change(
        "2026-11-12",
        "Unified Claude reaches Team and Enterprise",
        "Unified Claude, which brings chat and Cowork together in one "
        "conversation, is generally available on Team plans. On November 16 it "
        "became the default for eligible existing Enterprise organizations.",
        "https://claude.com/changelog/unified-claude-team-plans",
        ("beginner.html",),
    ),
    Change(
        "2026-11-12",
        "Gmail connector: attachments, and sending",
        "With the Gmail connector, Claude can now download a file attached to an "
        "email, such as a PDF or Office file, and work with it. Anthropic's help "
        "page also lists sending, replying to and forwarding email; outside Auto "
        "mode, Claude asks for your approval before each of these actions.",
        "https://support.claude.com/en/articles/10166901-use-google-workspace-connectors",
        ("workflows.html",),
        "2026-12-03",
    ),
    Change(
        "2026-11-13",
        "Share a project thread by link",
        "In beta on Pro and Max plans, you can share a thread from a personal "
        "project by link. A thread stays private until you share it. Anyone who "
        "opens the link must be signed in and can only read the thread, and viewers "
        "cannot see attachments.",
        "https://claude.com/changelog/share-threads-by-link",
        (),
        "2026-12-04",
    ),
    Change(
        "2026-11-17",
        "Claude for Outlook",
        "The Claude add-in for your Outlook inbox and calendar is out of public "
        "beta and available on all paid plans.",
        "https://claude.com/changelog/claude-for-outlook-generally-available",
        ("claude-office.html",),
    ),
    Change(
        "2026-11-20",
        "One Plugins page",
        "One Plugins page now replaces the separate Skills, Connectors and "
        "Plugins tabs on Free, Pro, Max and Ultra plans. It began rolling out to "
        "Team plans on November 30, with Enterprise to follow.",
        "https://claude.com/changelog/plugins-page",
        ("beginner.html", "level-2.html", "claude-plugins.html"),
        "2026-12-03",
    ),
    Change(
        "2026-11-20",
        "Computer use: Windows, and a Team and Enterprise beta",
        "Computer use is rolling out in beta to Team and Enterprise plans, and "
        "stays off until an owner turns it on. Anthropic's help page lists it on "
        "Pro, Max and Ultra in the Claude desktop app for both macOS and Windows.",
        "https://support.claude.com/en/articles/14128542-let-claude-use-your-computer-in-cowork",
        ("level-2.html",),
        "2026-12-03",
    ),
    Change(
        "2026-11-24",
        "Claude Sonnet 4.6 leaves the model selector on December 8",
        "On December 8, 2026, Claude Sonnet 4.6 leaves the model selector in chat "
        "and Cowork on Free, Pro, Max and Ultra plans. Nothing is deleted, and your "
        "Sonnet 4.6 chats start moving to Claude Sonnet 5.5 or your default model "
        "as you continue them. Some chats, tasks and scheduled tasks will not "
        "switch on their own, so pick Sonnet 5.5 in each one before December 8. "
        "Anthropic later added that on Pro, Max and Ultra plans Sonnet 4.6 also "
        "left the model list in Claude Code on December 17. Team and Enterprise "
        "plans, including Claude Code, are not part of this change.",
        "https://claude.com/changelog/claude-sonnet-4-6-leaves-the-model-selector",
        (),
        "2026-12-04",
    ),
    Change(
        "2026-11-24",
        "Install an artifact as a desktop app",
        "In beta, you can install a Claude artifact as a desktop app on Mac or "
        "Windows, with its own icon and window. Select Install as app in the "
        "artifact's menu in Claude Desktop. It is available on all plans. On Team "
        "plans it is on by default, though some organizations start with it off; on "
        "Enterprise plans it is off until an Owner turns it on.",
        "https://claude.com/changelog/install-claude-artifacts-as-apps",
        (),
        "2026-12-04",
    ),
    Change(
        "2026-11-24",
        "MCP servers can deliver skills",
        "In beta, an MCP server can bring its own skills alongside its tools. It is "
        "on by default on Pro, Max and Ultra plans, in Claude and in Claude Code "
        "2.1.331 or later; for Team and Enterprise members it stays off until an "
        "Owner turns it on. The desktop app does not support skills from "
        "connectors. A server can change its skills at any time, and a skill can "
        "direct Claude to run code, so use servers you trust. Out of beta since "
        "December 18. On January 21, 2027 it turns on by default for eligible "
        "Team and Enterprise members.",
        "https://claude.com/changelog/mcp-servers-now-deliver-skills",
        ("claude-plugins.html",),
    ),
    Change(
        "2026-11-30",
        "Dispatch is being retired",
        "Anthropic's help page, last updated November 30, says Dispatch turns off "
        "account by account with seven days' notice and is closed to new users. "
        "Start tasks from the Claude mobile app instead, and pick your computer "
        "under Devices when a task needs local files or apps.",
        "https://support.claude.com/en/articles/13947068-assign-tasks-from-anywhere-in-claude-cowork",
        ("level-2.html",),
        "2026-12-03",
    ),
    Change(
        "2026-11-30",
        "A new Projects, in beta",
        "The new Projects, where Claude runs related work as parallel threads, is "
        "in beta on Team and Enterprise plans.",
        "https://claude.com/changelog/claude-projects-beta-team-enterprise",
        ("beginner.html",),
    ),
    Change(
        "2026-11-30",
        "Ask Claude from inside an artifact",
        "In beta, you can ask Claude to change an artifact from inside it: select "
        "the Claude icon in the corner of an artifact you can edit and type what "
        "you want changed. Each edit saves as a new version you can reverse with "
        "Undo. It is rolling out to some Pro, Max and Ultra accounts on the web, "
        "in Claude Desktop and in mobile browsers, and requests count toward your "
        "plan's usage limits.",
        "https://claude.com/changelog/ask-claude-inside-artifacts-beta",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-01",
        "Claude Design has moved into Claude",
        "Claude Design now lives in Claude. The standalone site at "
        "claude.ai/design closes on December 14; move or download your projects "
        "before then.",
        "https://claude.com/changelog/claude-design-has-moved-into-claude",
        ("claude-design.html",),
        "2026-12-03",
    ),
    Change(
        "2026-12-01",
        "Claude on Apple Watch",
        "You can talk with Claude from your wrist: start a new voice conversation "
        "or approve actions. Claude for Apple Watch is available on Free, Pro, Max, "
        "Ultra, Team and Enterprise plans; on Enterprise it is off by default and "
        "an owner can turn it on. To start, update Claude on your iPhone, then open "
        "Claude on your watch with your iPhone nearby.",
        "https://claude.com/changelog/claude-comes-to-apple-watch",
        (),
        "2026-12-04",
    ),
    Change(
        "2026-12-04",
        "Computer use in Claude Code on Team and Enterprise",
        "In beta on Team and Enterprise plans, Claude Code can click and type in "
        "desktop apps you approve, from the Code tab in Claude Desktop on Mac and "
        "Windows or from the terminal on Mac. It is rolling out gradually and is "
        "off by default; an Owner or Primary Owner turns it on in Organization "
        "settings > Capabilities. If computer use is already on for your "
        "organization, nothing else needs turning on.",
        "https://claude.com/changelog/computer-use-in-claude-code-team-enterprise",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-07",
        "Google Drive connector changes only files Claude created",
        "Anthropic's help page now says the Google Drive connector can share, "
        "move or trash only files Claude created. Doing any of that to another "
        "file fails, including files of your own, so make those changes in "
        "Google Drive yourself.",
        "https://support.claude.com/en/articles/10166901-use-google-workspace-connectors",
        ("workflows.html",),
        "2026-12-07",
    ),
    Change(
        "2026-12-07",
        "The Plugins page reaches Enterprise",
        "Enterprise members now find skills and connectors as plugins on one "
        "Plugins page, which takes the place of Customize in the sidebar. It is "
        "rolling out to Enterprise plans in the web and desktop apps and is on by "
        "default.",
        "https://claude.com/changelog/plugins-page-on-enterprise-plans",
        ('claude-plugins.html',),
        "2026-12-20",
        (('claude-plugins.html', 'where-plugins-come-from'),),
    ),
    Change(
        "2026-12-07",
        "QuickBooks moves to a new plugin",
        "The new Intuit QuickBooks plugin replaces the older QuickBooks "
        "connector, which leaves Claude Marketplace on December 22, 2026 and "
        "stops working in January 2027. The plugin categorizes transactions, "
        "matches them with invoices and bills, and reconciles accounts with your "
        "bank statements. Add it from Plugins and connect your Intuit account. It "
        "is available in the US on every Claude plan, on web and desktop. Once "
        "you have switched, move your automations and skills over and disconnect "
        "the older connector.",
        "https://claude.com/changelog/bringing-quickbooks-financial-platform-into-claude",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-11",
        "Dispatch is retired",
        "Anthropic retired Dispatch for everyone on December 11. You can no "
        "longer send Dispatch messages, and scheduled tasks created in Dispatch "
        "no longer run on your computer. Where your organization allows it, "
        "you can save your Dispatch memory and chats: open Settings > Desktop "
        "app on the computer you used with Dispatch. The options stay at least "
        "30 days after your notice appeared.",
        "https://claude.com/changelog/dispatch-is-now-retired",
        ("level-2.html",),
        "2026-12-12",
        (("level-2.html", "dispatch-amp-mobile-control"),),
    ),
    Change(
        "2026-12-11",
        "Give Claude tasks in voice mode",
        "In voice mode you can now give Claude a task, such as making a "
        "presentation, writing a document or updating a spreadsheet, and keep "
        "talking while it works. You open the finished work in the same chat. In "
        "beta on Pro, Max, Ultra and Team plans in Claude for iOS and Android, "
        "Claude Desktop, the web and CarPlay. Tasks count toward your usage "
        "limits.",
        "https://claude.com/changelog/request-work-in-voice-mode",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-14",
        "Claude Design's standalone site has closed",
        "Anthropic closed claude.ai/design on December 14, 2026, and going there "
        "now opens Claude. Start a design in any chat, in Claude Code or from the "
        "Artifacts page. Anthropic's help page says you can still move or "
        "download projects from the old site before they are deleted, and names "
        "no date. Chats and comments from the old site do not move over and can "
        "no longer be read.",
        "https://claude.com/changelog/claude-design-built-into-claude",
        ('claude-design.html',),
        "2026-12-20",
        (('claude-design.html', 'what-claude-design-actually-is'),
         ('claude-design.html', 'step-two-hand-off-to-claude-design'),
         ('claude-design.html', 'brand-consistency-upload-once-use-forever'),
         ('claude-design.html', 'resources-and-next-steps')),
    ),
    Change(
        "2026-12-14",
        "Artifacts becomes Your library",
        "On Free, Pro, Max and Ultra plans, the sidebar's Artifacts row is now "
        "Your library, which keeps chats and artifacts together on the web and in "
        "Claude Desktop. Your existing chats and artifacts are all still there. "
        "Team and Enterprise plans and the mobile apps keep the Artifacts row.",
        "https://claude.com/changelog/your-library",
        ('claude-design.html',),
        "2026-12-20",
        (('claude-design.html', 'step-two-hand-off-to-claude-design'),
         ('claude-design.html', 'brand-consistency-upload-once-use-forever')),
    ),
    Change(
        "2026-12-14",
        "Move a chat into a project",
        "In beta, you can move your own chats into your private projects: in a "
        "chat's options menu, select Move to project, then choose a project. "
        "Moving a chat cannot be undone. It is rolling out to Pro, Max and Ultra "
        "users who have the new version of Projects.",
        "https://claude.com/changelog/move-chats-into-projects",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-14",
        "Ask Claude for a Home Screen widget",
        "In the Claude app for iPhone, iPad and Android, you can ask Claude in a "
        "chat to make a widget for your Home Screen. After you allow access, the "
        "widget can use a connector or websites and ask Claude, even when the app "
        "is closed. Asking Claude counts toward your usage limits. In beta on "
        "Pro, Max and Ultra plans, on iOS 26.4 and later and Android 12 and "
        "later.",
        "https://claude.com/changelog/home-screen-widgets-from-claude",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-14",
        "Claude Docs links open without an account",
        "Most new Claude Docs you share with Anyone with the link now open for "
        "people who have no Claude account. They can only view the doc. To share "
        "one, open the doc, click Share and choose Anyone with the link. "
        "Available on Free, Pro, Max and Ultra plans and on eligible Team and "
        "Enterprise plans, where an Owner decides whether members can share this "
        "way.",
        "https://claude.com/changelog/claude-docs-links-open-without-an-account",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-15",
        "Voice conversations in Claude Code",
        "You can have a voice conversation with Claude in Claude Code on the web "
        "and in the desktop app: select Talk to Claude in a session. Claude Code "
        "does what you ask and reports back. It works in cloud and local "
        "sessions, in beta on Pro, Max, Ultra and Team plans.",
        "https://claude.com/changelog/voice-conversations-in-claude-code",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-16",
        "Connect more than one Google account",
        "In beta on Free, Pro and Max plans, you can connect more than one Gmail, "
        "Google Calendar or Google Drive account, so one chat can search all your "
        "inboxes or find a time across your calendars. Open Gmail, Google "
        "Calendar or Google Drive in Customize and choose Add another account. It "
        "works on claude.ai, the desktop app and the iOS and Android apps. "
        "Anthropic's entry does not list Ultra.",
        "https://claude.com/changelog/connect-multiple-google-accounts",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-16",
        "Claude for Word lists its redlines in one place",
        "You can ask Claude for Word to work through a counterparty's markup. In "
        "tracked changes mode, each edit Claude makes comes back as a tracked "
        "change, listed in one place so you accept or reject each one yourself. "
        "Available in the Claude for Word add-in on Pro, Max, Team and Enterprise "
        "plans.",
        "https://claude.com/changelog/claude-for-word-redlining",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-17",
        "Claude Motion is generally available",
        "Claude Motion is out of beta on Team and Enterprise plans. On Enterprise "
        "it turns on by default on January 6, 2027 for eligible organizations "
        "that have not chosen a setting. Anthropic's help page now lists MP4 and "
        "GIF export, and adds music, voiceover, your own video and screen "
        "recording.",
        "https://claude.com/changelog/claude-motion-is-now-generally-available",
        ('claude-design.html', 'claude-office.html'),
        "2026-12-20",
        (('claude-design.html', 'what-claude-design-actually-is'),
         ('claude-office.html', 'which-tool')),
    ),
    Change(
        "2026-12-17",
        "Claude Sheets is generally available",
        "Claude Sheets is out of beta and rolling out on all plans, including "
        "Free. Ask for a tracker, budget or model in any chat and you get a "
        "spreadsheet with tabs and formulas that you and your team keep editing "
        "with Claude. New: connected sheets that fill a tab from a connector and "
        "refresh with a click, sliders for testing scenarios, charts on the grid, "
        "walkthroughs of large sheets, pivot tables and filter views. On "
        "Enterprise it turns on by default on January 6, 2027 for eligible "
        "organizations that have not chosen a setting.",
        "https://claude.com/changelog/claude-sheets-is-generally-available",
        ('claude-office.html',),
    ),
    Change(
        "2026-12-17",
        "Claude Whiteboards is generally available",
        "Claude Whiteboards is out of the beta it entered in November and is "
        "rolling out to Free, Pro, Max, Ultra, Team and Enterprise plans. Your "
        "team brainstorms with Claude on one shared board, and Claude can map out "
        "a plan, group notes by theme, or turn the board into a doc or deck. On "
        "the Free plan, boards cannot be shared by link or invite. It is on by "
        "default on Team plans; on Enterprise it turns on by default on January "
        "6, 2027 for eligible organizations that have not chosen a setting.",
        "https://claude.com/changelog/claude-whiteboards-is-now-generally-available",
        ('claude-office.html',),
    ),
    Change(
        "2026-12-17",
        "Dictate into any app with quick write",
        "In Claude Desktop for macOS, Windows and Linux (X11), quick write lets "
        "you dictate into other apps: hold Right Command on macOS, or Right Ctrl "
        "on Windows and Linux, and what you say is typed where your cursor is. It "
        "cleans up what you say unless you turn off Clean up dictation. Turn it "
        "on in Settings > Desktop app, under Quick write, with Dictate anywhere. "
        "Rolling out in beta on Free, Pro, Max and Ultra plans.",
        "https://claude.com/changelog/dictate-with-quick-write",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-17",
        "Live translation on your phone",
        "In beta, you and someone who speaks another language can share one phone "
        "while Claude translates out loud for both of you. On iPhone and Android, "
        "for Pro, Max and Ultra plans, in all 50 voice mode languages. Update the "
        "app, start a chat and ask Claude to help you talk with someone who "
        "speaks that language. Anthropic says to double-check anything important, "
        "since it can make mistakes.",
        "https://claude.com/changelog/claude-translates-face-to-face-conversations",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-18",
        "Send and save files through connectors",
        "You can ask Claude to send a file to a connected app, or save a file the "
        "app offers, such as putting a deck Claude made into your cloud storage. "
        "It works with directory connectors whose developers have added file "
        "support, and Claude asks before it sends the first file to each app. "
        "Generally available on the web, Claude Desktop, iOS and Android. On for "
        "Pro, Max and Ultra plans; on the Free plan it works in chats only and is "
        "still rolling out; on Team and Enterprise it stays off until an owner "
        "turns it on.",
        "https://claude.com/changelog/files-now-work-with-connectors",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-18",
        "Saved logins for the cloud browser",
        "During a browser task you can select Save for next time when you sign in "
        "to a site, and on later visits Claude's cloud browser can sign in for "
        "you. The browser enters your password, and password fields are hidden "
        "from Claude. By default a saved password is locked with your passkey and "
        "you approve each sign-in. If you set a login to Always allow, Claude can "
        "sign in without asking in most cases, and for those logins Anthropic "
        "holds the encryption key and can open the password. Many banks and "
        "single sign-on providers cannot be saved. In beta, rolling out on Pro, "
        "Max and Ultra plans in the US.",
        "https://claude.com/changelog/saved-logins-for-browser-tasks",
        (),
        "2026-12-20",
    ),
    Change(
        "2026-12-18",
        "Auto mode needs an updated app by February 16, 2027",
        "From February 16, 2027, auto mode will require server-side safety "
        "checks, and client-side checks will stop working. To keep using auto "
        "mode, update to Claude Desktop 19.9903.1 or later and Claude Code "
        "2.1.345 or later before then. Anthropic says that otherwise you may lose "
        "access to auto mode.",
        "https://claude.com/changelog/auto-mode-changes-february-16",
        (),
        "2026-12-20",
    ),
]
