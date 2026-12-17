<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=120 -->

# Testing

## Principles

- **Offline only.** A fixture in `tests/conftest.py` makes any real network
  connection fail the test. HTTP goes through `httpx.MockTransport`; DNS through
  an injected resolver; time through a fake clock (so delay tests take no time).
- **Test-first.** New behaviour starts with a failing test that cites its requirement ID.
- **Coverage gate:** 85 % line and branch coverage (currently about 97 %).

## Layout

| Folder | What it tests |
|---|---|
| `tests/unit/` | Extraction, text rules, domain helpers, OSINT checks, scoring, polite HTTP, rendering |
| `tests/contract/` | `report.json` validates against `specs/…/contracts/report.schema.json` |
| `tests/integration/` | CLI end to end, crawling a mocked Indeed site, labelled sample set (SC-001), determinism, duplicate templates |
| `tests/tools/` | The docs-maintenance tools themselves, plus live checks that the repo's docs are fresh, linked and generated |
| `tests/fixtures/` | Saved HTML pages used by the tests |
| `examples/postings/` | Labelled fictional postings (also used by the quickstart) |

## Running

```bash
make test                                  # all tests + coverage report
.venv/bin/pytest tests/unit/test_net.py -q  # one file
.venv/bin/pytest -k lookalike              # by name
```

## The labelled sample set

`examples/postings/*.json` carry a `label` of `scam` or `legitimate`. All
companies are fictional and all domains are reserved (`.example`), so no real
organisation is implicated. `tests/integration/test_sample_set.py` checks
success criterion SC-001: every scam scores ≥ 60 and every legitimate posting
scores ≤ 40. Add a sample whenever you add or reweight an indicator.

## Quality gates in CI

| Tool | Threshold |
|---|---|
| black | no diff |
| flake8 | no findings |
| pylint (src) | score ≥ 9.0 |
| pytest + coverage | all pass, ≥ 85 % |
| bandit | no findings |
| pip-audit | no known-vulnerable dependency |
| check_traceability | every FR covered |
| gen_docs --check | generated pages current |
| docs_freshness | no overdue page |
| check_links | no broken internal link |
| docs_impact (MRs) | code changes come with doc changes, or a waiver |
