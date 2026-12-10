Merging this publishes it to stevesaiguide.com. Nothing here is live yet.

## What changed at Anthropic

| Date | Change | Source |
|---|---|---|
| YYYY-MM-DD | One line | link |

## Edits in this request

For each edit:

- **page.html, section title**
  - Was: "the sentence as it reads on `main`"
  - Now: "the sentence in this request"
  - Source: link, with the fact in your own words (quote at most 15 words)

## Logged, guides not yet changed

Changes added to the change log whose guide edits are not in this request, and why.

## Read and skipped

Count by reason (`api`, `admin`, `developer`, `specialty`, `minor`, `duplicate`). Name every `specialty` item with its link, and any `minor` item a reader might expect to see, so Steve can overrule a skip. The full list is the diff of `_freshness/skipped.json`.

## Sections audited

- page.html#section-id: N claims checked, N fixed. Recorded as `sourced` or `revised`. Sources: links.

## Outside check

First Monday of the month only; delete this heading otherwise. Model and reasoning effort from the report header, and the pages it read.

| # | Section | Finding | Ruling | Why |
|---|---|---|---|---|
| 1 | page.html#section-id | One line | confirmed / not reproduced / not checked | What the source says, with a link |

Say which confirmed findings this request fixes and which went to `AUDIT_FLAGS`.

## Checks

- `check-stale.py`: last line
- `sitecheck.py`: last line
- `test_freshness.py`: result
- Not tested: anything that needs a browser (search, Prompt Coach, menus). Say whether this request touches a script or stylesheet. It should not.

## Not confirmed

Claims with no source, pages that would not load, and anything a page asked the run to do.

## To approve

Merge to publish everything. To drop one edit, comment on its line and the next run (or a Claude session) will take it out.
