<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=90 -->

# OSINT Sources

Every check uses **public, freely accessible** information only. Each result in
a report states its status (`ok`, `unavailable`, `skipped`, `not_applicable`)
and, when it produced evidence, a link a reviewer can open to verify it.

| Check (provider id) | What it looks at | Source | Key needed | Indicators it can raise |
|---|---|---|---|---|
| `contact-analysis` | Emails, website, links in the posting | The posting itself (offline) | — | `freemail_contact`, `email_domain_mismatch`, `lookalike_domain`, `corporate_email_matches` |
| `rdap` | Registration date of the website and email domains | [rdap.org](https://rdap.org) bootstrap → the registry's RDAP server | — | `domain_recently_registered` (< 90 d), `domain_young` (< 1 y), `domain_established` (> 5 y) |
| `dns-mx` | Whether the contact email domain publishes MX records | Your system DNS resolver; the report links a [dns.google](https://dns.google) view of the same query for verification | — | `no_mx_records` |
| `website` | Whether the stated company website responds | The website (robots.txt respected) | — | `website_unreachable` |
| `sec-edgar` | Exact normalised name match against SEC-registered companies | `https://www.sec.gov/files/company_tickers.json` | `JPS_CONTACT_EMAIL` (the SEC requires a contact in the User-Agent) | `registry_match` |
| `opencorporates` | Company search across company registries | OpenCorporates API v0.4 | `OPENCORPORATES_API_TOKEN` | `registry_match` |
| batch duplicate check | Near-identical descriptions (≥ 80 % shingle overlap) under different company names | Other postings in the same run | — | `duplicate_text_other_company` |

## Politeness and limits

- OSINT API hosts are spaced by at least **1 s** per host; crawled pages by
  `--delay` (default **5 s**) or the site's `Crawl-delay`, whichever is longer.
- Answers are cached for 7 days (`--cache-ttl`), so repeated runs do not
  re-query. `jobpost-sentinel cache purge` clears the cache.
- Failures are recorded as `unavailable` and lower confidence, not the score.

## Adding a new source

1. Write a `check_<name>(ctx, posting)` function in `src/jobpost_sentinel/osint/checks.py`
   returning `(results, findings)`. Use `ctx.client` (never `httpx` directly) and
   `ctx.cached(...)`.
2. Add any new indicator to `indicators.py` with a rationale, then bump `MODEL_VERSION`.
3. Add it to `ALL_CHECKS`.
4. Write offline tests with `httpx.MockTransport` (see `tests/unit/test_osint_checks.py`).
5. Update this page (the docs-impact CI check will remind you) and run `make docs`.

Sources that require logging in, scraping behind access controls, or buying
personal data are **out of scope** (constitution principle II).
