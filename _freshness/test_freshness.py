#!/usr/bin/env python3
"""Tests for the freshness pipeline. Run: python3 _freshness/test_freshness.py"""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))

import audit_queue  # noqa: E402
import citation_lint  # noqa: E402
import outside_check  # noqa: E402
import site_blocks  # noqa: E402
import sitecheck  # noqa: E402
import watch  # noqa: E402
from site_data import (CITATIONS, GUIDES, SECTION_CHECKS, Change,  # noqa: E402
                       CheckKind, Citation, revised, sourced)


def load_script(name):
    """Import a build script whose file name has a hyphen in it."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stamps = load_script("build-stamps")
lint = load_script("check-stale")

PAGE = (
    "<html><head><style>p{color:red}</style><script>var nonce='abc123'</script></head>"
    "<body><nav><a>Pricing</a></nav><h1>Use  connectors</h1><p>Updated over a week ago</p>"
    "<p>Claude asks before each action.</p><svg><text>icon</text></svg></body></html>"
)
GUIDE = (
    '<a href="https://claude.com/download">get it</a>'
    '<div class="accordion" id="first"><a href="https://support.claude.com/en/articles/1-a#top">a</a></div>'
    '<div class="accordion" id="second"><a href="https://support.claude.com/en/articles/1-a/">a</a>'
    '<a href="https://anthropic.com">home</a><a href="https://example.com/x">x</a></div>'
)


class PageTextTest(unittest.TestCase):
    def test_keeps_visible_text_and_drops_scripts_styles_and_volatile_lines(self):
        text = watch.page_text(PAGE)
        self.assertEqual(text, "Use connectors\nClaude asks before each action.")

    def test_same_page_with_a_new_nonce_gives_the_same_text(self):
        other = PAGE.replace("abc123", "zzz999").replace("over a week ago", "today")
        self.assertEqual(watch.page_text(PAGE), watch.page_text(other))

    def test_an_updated_line_with_a_colon_is_volatile_too(self):
        page = "<html><body><p>Updated: 11 days ago</p><p>Skills are reusable.</p></body></html>"
        self.assertEqual(watch.page_text(page), "Skills are reusable.")


class SourceHostTest(unittest.TestCase):
    def test_an_openai_help_article_is_a_source(self):
        self.assertTrue(watch.is_source("https://help.openai.com/en/articles/1-a"))

    def test_a_bare_host_or_an_unlisted_host_is_not(self):
        self.assertFalse(watch.is_source("https://help.openai.com"))
        self.assertFalse(watch.is_source("https://openai.com/enterprise-privacy"))


class CitedSourcesTest(unittest.TestCase):
    def test_maps_each_source_to_the_sections_that_cite_it(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "guide.html").write_text(GUIDE, encoding="utf-8")
            cited = watch.cited_sources(root)
        self.assertEqual(
            cited,
            {
                "https://claude.com/download": ["guide.html"],
                "https://support.claude.com/en/articles/1-a": ["guide.html#first", "guide.html#second"],
            },
        )


class CompareTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.snapshots = Path(self.folder.name)
        self.url = "https://support.claude.com/en/articles/1-a"

    def tearDown(self):
        self.folder.cleanup()

    def status(self, text, error=""):
        entry = watch.compare(self.url, ["guide.html#first"], text, error, self.snapshots)
        return entry

    def test_first_sight_is_new_then_same_then_changed(self):
        self.assertEqual(self.status("one\ntwo")["status"], watch.STATUS_NEW)
        (self.snapshots / f"{watch.slug(self.url)}.txt").write_text("one\ntwo", encoding="utf-8")
        self.assertEqual(self.status("one\ntwo")["status"], watch.STATUS_SAME)
        changed = self.status("one\nthree")
        self.assertEqual(changed["status"], watch.STATUS_CHANGED)
        self.assertIn("-two", changed["diff"])
        self.assertIn("+three", changed["diff"])

    def test_a_failed_fetch_is_unreachable_and_never_reads_as_changed(self):
        (self.snapshots / f"{watch.slug(self.url)}.txt").write_text("one", encoding="utf-8")
        entry = self.status("", "HTTPError: 403")
        self.assertEqual(entry["status"], watch.STATUS_UNREACHABLE)
        self.assertEqual(entry["diff"], [])

    def test_a_long_diff_is_capped(self):
        old = "\n".join(f"old {n}" for n in range(300))
        new = "\n".join(f"new {n}" for n in range(300))
        diff = watch.text_diff(old, new)
        self.assertEqual(len(diff), watch.DIFF_LINE_LIMIT + 1)


class UnloggedTest(unittest.TestCase):
    PAGES = {
        1: '<a href="/changelog/new-one"><h3>A  new one</h3></a><a href="/changelog/new-one">again</a><a href="/changelog/logged">b</a>',
        2: '<a href="https://claude.com/changelog/skipped">c</a><a class="x" href="/changelog/older-new">Older</a>',
        3: '<a href="/changelog/logged">b</a>',
        4: '<a href="/changelog/never-reached">e</a>',
    }

    def fetch_page(self, url):
        page = int(url.split("page=")[1])
        self.fetched.append(page)
        return self.PAGES.get(page, ""), ""

    def test_lists_entries_nobody_ruled_on_and_stops_at_a_page_with_nothing_new(self):
        self.fetched = []
        urls = watch.unlogged_entries({"logged", "skipped"}, self.fetch_page)
        self.assertEqual(
            urls,
            ["A new one | https://claude.com/changelog/new-one", "Older | https://claude.com/changelog/older-new"],
        )
        self.assertEqual(self.fetched, [1, 2, 3])

    def test_logged_slugs_come_from_change_sources(self):
        class Change:
            def __init__(self, source):
                self.source = source

        changes = [Change("https://claude.com/changelog/ultra-plan/"), Change("https://support.claude.com/en/articles/1-a")]
        self.assertEqual(watch.logged_slugs(changes), {"ultra-plan"})

    def test_a_missing_skip_file_means_nothing_skipped(self):
        self.assertEqual(watch.skipped_slugs(Path("/nonexistent/skipped.json")), set())


class AcceptTest(unittest.TestCase):
    def test_accept_promotes_pending_pages_to_the_baseline(self):
        with tempfile.TemporaryDirectory() as folder:
            state = Path(folder)
            for name in ("pending", "snapshots"):
                (state / name).mkdir()
            (state / "pending" / "abc.txt").write_text("today", encoding="utf-8")
            (state / "snapshots" / "abc.txt").write_text("last week", encoding="utf-8")
            count = watch.accept(state)
            promoted = (state / "snapshots" / "abc.txt").read_text(encoding="utf-8")
        self.assertEqual(count, 1)
        self.assertEqual(promoted, "today")


class SiteCheckTest(unittest.TestCase):
    def test_clean_pages_have_no_problems(self):
        pages = {
            "a.html": '<div id="top"><a href="#top">up</a><a href="b.html#there">b</a></div>',
            "b.html": '<div id="there"><a href="https://x.test/#gone">out</a></div>',
        }
        self.assertEqual(sitecheck.problems_in(pages), set())

    def test_finds_unbalanced_divs_duplicate_ids_and_dead_anchors(self):
        pages = {
            "a.html": '<div id="top"><div id="top"><a href="#nope">x</a><a href="b.html#gone">y</a></div>',
            "b.html": '<div id="there"></div>',
        }
        self.assertEqual(
            sitecheck.problems_in(pages),
            {
                "a.html: div tags do not balance (2 open, 1 close)",
                "a.html: id used more than once: top",
                "a.html: link to missing anchor #nope",
                "a.html: link to missing anchor b.html#gone",
            },
        )


class AuditQueueTest(unittest.TestCase):
    SECTIONS = [("a.html", "one"), ("a.html", "two"), ("b.html", "three"),
                ("b.html", "four"), ("b.html", "five")]

    def test_unchecked_first_then_revised_then_the_oldest_source_check(self):
        checks = {
            ("a.html", "one"): sourced("2026-12-04", "the paper"),
            ("b.html", "three"): sourced("2026-10-14", "the help page"),
            ("b.html", "four"): revised("2026-12-06"),
        }
        chosen = audit_queue.queue(self.SECTIONS, checks, {}, 5)
        self.assertEqual(chosen, [("a.html", "two"), ("b.html", "five"), ("b.html", "four"),
                                  ("b.html", "three"), ("a.html", "one")])

    def test_a_reported_section_jumps_the_queue_until_a_later_source_check(self):
        flags = {("a.html", "one"): "2026-12-05", ("b.html", "four"): "2026-12-05",
                 ("b.html", "three"): "2026-12-05"}
        checks = {
            ("a.html", "one"): sourced("2026-12-04", "read before the report"),
            ("b.html", "four"): revised("2026-12-06"),
            ("b.html", "three"): sourced("2026-12-06", "read after the report"),
        }
        chosen = audit_queue.queue(self.SECTIONS, checks, flags, 3)
        self.assertEqual(chosen, [("a.html", "one"), ("b.html", "four"), ("a.html", "two")])
        self.assertIn("reported 2026-12-05", audit_queue.describe(("a.html", "one"), checks, flags))
        self.assertNotIn("reported", audit_queue.describe(("b.html", "three"), checks, flags))

    def test_a_source_check_made_the_same_day_does_not_clear_a_report(self):
        flags = {("a.html", "one"): "2026-12-07"}
        checks = {("a.html", "one"): sourced("2026-12-07", "read before the outside check ran")}
        chosen = audit_queue.queue(self.SECTIONS, checks, flags, 1)
        self.assertEqual(chosen, [("a.html", "one")])


class StampKindTest(unittest.TestCase):
    CHECKS = {
        ("x.html", "sourced"): sourced("2026-12-04", "the paper, full text"),
        ("x.html", "revised"): revised("2026-12-04"),
        ("x.html", "stale"): sourced("2026-01-01", "read before the last edition"),
    }

    def verb(self, section_id):
        text = stamps.section_verb("x.html", section_id, self.CHECKS)
        return text

    def test_each_kind_of_check_prints_its_own_words(self):
        self.assertEqual(self.verb("sourced"), "Checked against sources,")
        self.assertEqual(self.verb("revised"), "Revised")
        self.assertEqual(self.verb("never"), "Updated")

    def test_a_check_older_than_the_page_revision_reads_updated(self):
        self.assertEqual(self.verb("stale"), "Updated")
        self.assertEqual(stamps.section_date("x.html", "stale", self.CHECKS),
                         site_blocks.BASE_EDITION)

    def test_a_source_check_must_name_its_sources(self):
        with self.assertRaises(ValueError):
            sourced("2026-12-04", "  ")
        unnamed = [key for key, check in SECTION_CHECKS.items()
                   if check.kind is CheckKind.SOURCE and not check.sources.strip()]
        self.assertEqual(unnamed, [])


class ChangeScopeTest(unittest.TestCase):
    SOURCE = "https://claude.com/changelog/x"
    SCOPED = Change("2026-10-22", "t", "b", SOURCE, ("x.html", "y.html"), "2026-12-09",
                    (("x.html", "named"),))
    CHECKS = {
        ("x.html", "named"): sourced("2026-12-04", "the paper"),
        ("x.html", "other"): sourced("2026-12-04", "the paper"),
        ("y.html", "any"): sourced("2026-12-04", "the paper"),
    }

    def setUp(self):
        for name, value in (("CHANGES", [self.SCOPED]), ("SECTION_CHECKS", self.CHECKS)):
            patcher = mock.patch.object(site_blocks, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_a_change_that_names_sections_moves_only_those(self):
        self.assertEqual(stamps.section_verb("x.html", "named", self.CHECKS), "Updated")
        self.assertEqual(stamps.section_date("x.html", "named", self.CHECKS), "2026-12-09")
        self.assertEqual(stamps.section_verb("x.html", "other", self.CHECKS), "Checked against sources,")
        self.assertEqual(stamps.section_date("x.html", "other", self.CHECKS), "2026-12-04")

    def test_a_page_with_no_section_named_moves_whole(self):
        self.assertEqual(stamps.section_verb("y.html", "any", self.CHECKS), "Updated")
        self.assertEqual(stamps.section_date("y.html", "any", self.CHECKS), "2026-12-09")

    def test_a_named_section_checked_that_day_keeps_its_check(self):
        checks = {("x.html", "named"): sourced("2026-12-09", "the help page")}
        self.assertEqual(stamps.section_verb("x.html", "named", checks), "Checked against sources,")

    def test_the_page_date_still_follows_a_scoped_change(self):
        self.assertEqual(site_blocks.page_date("x.html"), "2026-12-09")

    def test_a_stray_section_says_which_half_is_wrong(self):
        ids_by_page = {"x.html": {"named"}, "z.html": {"named"}}
        wrong_id = self.SCOPED._replace(sections=(("x.html", "missing"),))
        wrong_page = self.SCOPED._replace(sections=(("z.html", "named"),))
        self.assertEqual(site_blocks.stray_sections(self.SCOPED, ids_by_page), [])
        self.assertEqual(site_blocks.stray_sections(wrong_id, ids_by_page),
                         [("x.html", "missing", site_blocks.NO_SUCH_SECTION)])
        self.assertEqual(site_blocks.stray_sections(wrong_page, ids_by_page),
                         [("z.html", "named", site_blocks.PAGE_NOT_LISTED)])

    def test_a_pair_named_twice_is_reported_once(self):
        twice = self.SCOPED._replace(sections=(("x.html", "missing"),) * 2)
        self.assertEqual(len(site_blocks.stray_sections(twice, {"x.html": {"named"}})), 1)

    def test_sections_without_the_outer_tuple_names_the_change(self):
        flat = self.SCOPED._replace(title="Flat entry", sections=("x.html", "named"))
        with self.assertRaisesRegex(ValueError, "Flat entry"):
            site_blocks.change_touches(flat, "x.html", "named")

    def test_the_lint_counts_only_stamped_sections_on_guides(self):
        page = ('<div id="named">not a section</div>'
                '<div class="accordion" id="real"></div>')
        change = self.SCOPED._replace(sections=(("x.html", "named"), ("x.html", "real")))
        with mock.patch.object(stamps, "CHANGES", [change]), \
                mock.patch.object(lint, "GUIDE_FILES", {"x.html"}):
            findings = lint.check_change_sections({"x.html": page, "y.html": page}, stamps)
        self.assertEqual([(f.level, f.where) for f in findings], [(lint.FAIL, "x.html")])
        self.assertIn("#named", findings[0].message)
        self.assertIn(site_blocks.NO_SUCH_SECTION, findings[0].message)


class PageDateTest(unittest.TestCase):
    CHANGES = [Change("2026-10-01", "t", "b", "https://claude.com/changelog/x", ("x.html", "y.html"), "2026-10-05")]
    CHECKS = {("x.html", "one"): revised("2026-12-03"), ("x.html", "two"): sourced("2026-11-02", "the paper")}

    def setUp(self):
        for name, value in (("CHANGES", self.CHANGES), ("SECTION_CHECKS", self.CHECKS)):
            patcher = mock.patch.object(site_blocks, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_a_page_date_follows_its_newest_section_check(self):
        self.assertEqual(site_blocks.page_date("x.html"), "2026-12-03")
        self.assertEqual(site_blocks.change_date("x.html"), "2026-10-05")

    def test_a_page_with_no_checks_keeps_its_change_date(self):
        self.assertEqual(site_blocks.page_date("y.html"), "2026-10-05")

    def test_home_tracks_the_newest_date_on_the_site(self):
        self.assertEqual(site_blocks.page_date(site_blocks.HOME_PAGE), "2026-12-03")


class CitationLedgerTest(unittest.TestCase):
    PAPER = "https://arxiv.org/abs/2601.00001"
    PAGE = (
        '<style>.bar { width: 40% }</style>\n'
        '<div class="accordion" id="research">\n'
        f'<p>A 2026 study (<a href="{PAPER}">arXiv:2601.00001</a>) found a drop of\n'
        '12.5 points, from 94% to 81.5%, p = 0.03.</p>\n'
        '</div>\n'
        '<div class="accordion" id="advice">\n'
        '<p>Make the summary 30% shorter.</p>\n'
        '</div>\n'
    )
    LEDGER = [Citation("the-study-2026", PAPER, "2026-12-01",
                       {"g.html": ("12.5 points", "94% to 81.5%", "p = 0.03")})]

    def problems(self, page=None, ledger=None, today="2026-12-07"):
        sources = {"g.html": self.PAGE if page is None else page}
        found = citation_lint.check(sources, {"g.html"}, self.LEDGER if ledger is None else ledger, today)
        return found

    def test_a_page_whose_figures_are_all_in_the_ledger_passes(self):
        self.assertEqual(self.problems(), [])

    def test_removing_the_entry_fails_on_each_line_that_holds_its_figures(self):
        found = self.problems(ledger=[])
        self.assertEqual({p.level for p in found}, {citation_lint.FAIL})
        self.assertEqual([p.where for p in found],
                         ["g.html:3", "g.html:4", "g.html:4", "g.html:4", "g.html:4"])
        self.assertIn("2601.00001", found[0].message)
        self.assertIn('"12.5 points"', found[1].message)

    def test_changing_a_figure_on_the_page_fails_both_ways(self):
        found = self.problems(page=self.PAGE.replace("94% to 81.5%", "94% to 71.5%"))
        self.assertEqual([p.where for p in found], ["g.html", "g.html:4"])
        self.assertIn('ledger figure "94% to 81.5%"', found[0].message)
        self.assertIn('research figure "71.5%"', found[1].message)

    def test_part_of_a_listed_number_does_not_count_as_listed(self):
        found = self.problems(page=self.PAGE.replace("from 94%", "from 4%"))
        self.assertIn('research figure "4%"', [p.message[:20] for p in found if p.where == "g.html:4"])

    def test_dropping_the_link_to_the_source_fails(self):
        found = self.problems(page=self.PAGE.replace(f'href="{self.PAPER}"', 'href="#"'))
        self.assertEqual([p.message for p in found],
                         [f"quotes the-study-2026 and does not link {self.PAPER}"])

    def test_a_section_with_no_study_in_it_is_left_alone(self):
        advice_only = self.PAGE.split('<div class="accordion" id="advice">')[1]
        found = self.problems(page='<div class="accordion" id="advice">' + advice_only, ledger=[])
        self.assertEqual(found, [])

    def test_a_source_not_read_for_180_days_is_a_warning(self):
        self.assertEqual(self.problems(today="2026-05-30"), [])
        found = self.problems(today="2027-06-01")
        self.assertEqual([(p.level, p.where) for p in found], [(citation_lint.WARN, "site_data.py")])

    def test_the_site_itself_passes_its_own_ledger(self):
        guides = {guide.file for guide in GUIDES}
        sources = {path.name: path.read_text(encoding="utf-8") for path in ROOT.glob("*.html")}
        newest = max(citation.read for citation in CITATIONS)
        self.assertEqual(citation_lint.check(sources, guides, CITATIONS, newest), [])


class OutsideCheckTest(unittest.TestCase):
    def test_the_monthly_groups_cover_every_guide_once(self):
        grouped = [page for group in outside_check.GROUPS for page in group]
        self.assertEqual(sorted(grouped), sorted(guide.file for guide in GUIDES))
        months = {outside_check.group_for(month) for month in range(1, 13)}
        self.assertEqual(months, set(outside_check.GROUPS))

    def test_section_text_keeps_link_addresses_and_drops_the_stamp(self):
        source = (
            '<div class="accordion" id="first"><p>See <a href="https://arxiv.org/abs/1">the paper</a>'
            ' and <a href="#second">below</a>.</p>'
            "<!-- SAG-CHECKED:START x --><p>Checked December 2026</p><!-- /SAG-CHECKED:END --></div>"
            '<div class="accordion" id="second"><p>Two</p></div>'
            "<p>Written by the author</p>"
        )
        sections = outside_check.section_texts("g.html", source)
        self.assertEqual(sections, [
            ("## g.html#first", "See\nthe paper\n(https://arxiv.org/abs/1)\nand\nbelow\n."),
            ("## g.html#second", "Two"),
        ])

    def test_the_bundle_is_the_prompt_then_the_date_then_the_text(self):
        text = outside_check.bundle(("prompting.html",), today="2026-12-07")
        self.assertTrue(text.startswith("You are reviewing pages from stevesaiguide.com"))
        self.assertIn("Today's date: 2026-12-07.", text)
        self.assertIn("## prompting.html#stop-googling-start-prompting", text)
        self.assertNotIn("Steve chose Codex", text)


if __name__ == "__main__":
    unittest.main()
