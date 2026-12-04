#!/usr/bin/env python3
"""Tests for the freshness pipeline. Run: python3 _freshness/test_freshness.py"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import audit_queue  # noqa: E402
import sitecheck  # noqa: E402
import watch  # noqa: E402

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
    def test_never_checked_sections_come_first_then_the_oldest_check(self):
        sections = [("a.html", "one"), ("a.html", "two"), ("b.html", "three"), ("b.html", "four")]
        checks = {("a.html", "one"): "2026-12-04", ("b.html", "three"): "2026-10-14"}
        chosen = audit_queue.queue(sections, checks, 3)
        self.assertEqual(chosen, [("a.html", "two"), ("b.html", "four"), ("b.html", "three")])


if __name__ == "__main__":
    unittest.main()
