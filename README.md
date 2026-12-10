# cowork-guide

Source for [stevesaiguide.com](https://stevesaiguide.com): Steve's AI Guide, a set of guides to using Claude for knowledge work. Static HTML on GitHub Pages. A push to `main` is live in about two minutes.

## Before every push

```bash
python3 build-nav.py
python3 build-search-index.py
python3 build-stamps.py
python3 build-covers.py
python3 build-search-index.py
python3 build-nav.py
python3 check-stale.py
```

- `build-nav.py` writes the shared header into every page, between the `SAG-NAV` markers. Never edit that block by hand.
  It also stamps `?v=<hash>` on every shared stylesheet and script link (design-system.css, nav.css, cover.css, nav.js, search.js, sections.js, progress.js), so rerun it after editing any of those files; `check-stale.py` fails when a page's hash is behind the file.
- `progress.js` remembers the section a reader reached in each guide (localStorage, this browser only) and drives the "Continue" rows and hero button on the homepage, the reading line at the top of the viewport, and the "Resume" link in the path rail.
- `build-search-index.py` rebuilds `search-index.json` from the pages.
- `build-stamps.py` writes the dated line at the end of every guide section, between `SAG-CHECKED` markers. Never edit that block by hand.
- `build-covers.py` stamps the paper cover into each guide hero, between `SAG-COVER` markers. Never edit that block by hand. It reads the date `build-nav.py` wrote, so it runs after it.
- `check-stale.py` fails on product names the app no longer uses, guide counts that disagree with the path, broken local links, a search index older than the pages, a section stamp or a cover behind the data, and a `?v=` hash behind its file.

### Section stamps and page dates

`site_data.SECTION_CHECKS` records what was done to a section, and the stamp prints it:

- `("page.html", "section-id"): sourced("YYYY-MM-DD", "what was opened")` prints "Checked against sources, <month>". Every checkable claim in the section was read against its source that day. The second value names the sources and cannot be empty.
- `("page.html", "section-id"): revised("YYYY-MM-DD")` prints "Revised <month>". The section was edited and its claims were not all re-read.
- No entry, or an entry older than the last product change that touched the section, prints "Updated <month>" with the date of that change. A change touches the sections it names in `sections`; on a listed page where it names none, it touches every section.

A guide's cover, hero badge, footer and sitemap date follow `site_blocks.page_date()`: the newest of the product changes in `CHANGES` that name the page and the page's `SECTION_CHECKS` dates. A study's own date in the text never moves.

### Citation ledger

`site_data.CITATIONS` holds one entry per study or vendor test a guide quotes numbers from: a key, the source link, the day the source was last read (`read`), and the figures each page quotes, written as they appear in the text. `citation_lint.py`, run by `check-stale.py`, fails when:

- a page no longer holds a figure its entry quotes, or no longer links the source;
- a guide section that reports research (it names a study, a paper, researchers, arXiv, a journal) holds a percentage, a p-value, a "points" figure, an arXiv id or a DOI that no entry for that page lists.

It warns when `read` is more than 180 days old. Add the entry in the same change that adds the figure, after reading the source itself.

`build-og.py` draws the share images in `assets/` from the same cover and date (it needs Google Chrome). Run it after adding a guide, changing a cover line in `site_data.COVERS`, or when `build-covers.py` reports that a cover's date moved: `python3 build-og.py prompting.html` redraws one guide's card.

## Where things live

- `site_data.py` holds the guide order, the app list, and the dated log of product changes. Add or reorder a guide there, then run the three commands.
- Homepage guide cards in `index.html` are written by hand. The lint checks their order and section counts.

## Weekly freshness check

`_freshness/` holds a pipeline that watches Anthropic's official pages, drafts the updates they call for, and opens one pull request for Steve to approve. Merging is the only way a draft reaches the site. The steps are in `_freshness/RUNBOOK.md`.

- `watch.py` fetches the change log, articles, news, and every Anthropic page a guide cites, and reports which ones changed since the last accepted run. It also lists each change-log entry that is neither logged in `site_data.CHANGES` nor ruled out in `_freshness/skipped.json`. Page copies stay outside the repo, in `~/.stevesaiguide-freshness`.
- `audit_queue.py` names the sections most in need of a source check: reported problems (`site_data.AUDIT_FLAGS`) first, then never checked, then revised, then the oldest source checks.
- `sitecheck.py` fails on unbalanced divs, repeated ids and dead anchors that `main` does not already have.
- `outside_check.py` builds the bundle for the monthly outside check: the prompt in `outside-check-prompt.md` plus the text of a third of the guides. A model from another vendor (Codex) reads it on the first Monday of the month, and every finding is re-derived before any edit.
- `test_freshness.py` tests all of them, plus the stamp wording and page dates.

GitHub Pages does not serve folders that start with an underscore.

## Preview

```bash
python3 -m http.server 4170
```

Open `http://localhost:4170`. Root-relative links break when a page is opened as a file.
