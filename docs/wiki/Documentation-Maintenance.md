<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=90 -->

# Documentation Maintenance: How Docs Are Kept From Going Stale

Docs go stale in three ways: **the code changes and the docs don't**, **nobody
re-reads a page for a year**, and **links rot**. Each has an automated guard.

## The seven measures

| # | Measure | Catches | Enforced by |
|---|---|---|---|
| 1 | **Docs live in the repo** (`docs/wiki/`) and are published to both wikis by CI | Wiki edits that bypass review; two wikis drifting apart | `wiki:publish` job and GitHub `wiki.yml`; publishing overwrites manual edits |
| 2 | **Generated reference pages**: [Scoring Indicators](Scoring-Indicators) and [CLI Reference](CLI-Reference) are built from the code | Weights, flags or help text changed without updating the docs | `docs:generated` runs `tools/gen_docs.py --check` and fails on any difference |
| 3 | **Docs-impact rule**: an MR that changes `src/`, `tools/`, `pyproject.toml` or CI config must also change `docs/`, `README.md`, `CHANGELOG.md` or `specs/` | Behaviour changes with no doc update | `docs:impact` (`tools/docs_impact.py`); waived only by the MR label `docs::not-needed` or `[docs-not-needed]` in a commit message, both visible to reviewers |
| 4 | **Owner and review date on every hand-written page** (`doc-meta` comment) | Pages nobody has checked in months | `docs:freshness` (`tools/docs_freshness.py`) fails when `last_reviewed + review_every_days` has passed; it also runs on the **weekly schedule**, so it fails even with no commits |
| 5 | **Spec ↔ test traceability** | Specs promising behaviour that nothing verifies | `docs:traceability` (`tools/check_traceability.py`) |
| 6 | **Link checking**: internal links on every pipeline, external links weekly | Renamed pages, moved files, dead external sources | `docs:links` (`tools/check_links.py`), `docs:external-links` (lychee) |
| 7 | **Review checklist** in the MR template, plus CODEOWNERS on `docs/` and `specs/` | Human judgement: is the page still *true*, not just present? | Maintainer approval required |

## The doc-meta comment

Every hand-written page in `docs/wiki/` (and `README.md`, `CONTRIBUTING.md`,
`SECURITY.md`) starts with:

```html
<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=90 -->
```

- **owner:** who is asked to review it (a GitLab user or group handle).
- **last_reviewed:** the date someone last confirmed the whole page is still accurate.
- **review_every_days:** 1–365. Use short intervals for pages that describe
  things outside our control (e.g. 60 days for
  [Submitting Reports to Indeed](Submitting-Reports-to-Indeed)), longer ones for stable pages.

The comment is invisible when GitLab, GitHub or the wikis render the page.

## When a page is overdue

1. Read the page against the current code and the outside world (Indeed's UI,
   API terms of the OSINT sources…).
2. Fix what is wrong.
3. Mark it reviewed: `python tools/docs_freshness.py --bump docs/wiki/<Page>.md`.
4. Open an MR. The bump is reviewed like any other change.

To see what is due soon: `python tools/docs_freshness.py --warn-days 21`.

## Adding a page

1. Create `docs/wiki/<Page-Name>.md` with a doc-meta comment (CI fails without one).
2. Link it from [Home](Home) and `_Sidebar.md`.
3. Use wiki-style links between pages (`[Usage](Usage)`) and relative paths for
   repository files. The publish job rewrites the latter into absolute links.

## Changing generated pages

Don't edit them by hand. Change the code (`indicators.py` or `cli.py`), then:

```bash
make docs     # regenerates docs/wiki/Scoring-Indicators.md and CLI-Reference.md
```

## Why not just "remember to update the docs"?

Because that is the process that produces stale docs. Each rule above turns a
good intention into a failing pipeline that someone has to look at.
