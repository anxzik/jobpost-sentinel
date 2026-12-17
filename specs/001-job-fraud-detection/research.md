# Research: Job Fraud Detection

## R1. How to obtain postings

- **Decision**: Default to file input; offer a polite, robots.txt-respecting
  fetcher for individual posting URLs and search pages.
- **Rationale**: Indeed's Terms of Service restrict automated access and its
  robots.txt disallows many paths. A crawler that bypassed either would be
  unlawful or unethical (constitution II). JSON-LD `JobPosting` markup is
  embedded in posting pages for search engines, which makes parsing a single
  permitted page reliable.
- **Alternatives**: Headless browser with stealth plugins (rejected: bypasses
  access controls); third-party scraping APIs (rejected: same problem,
  outsourced); official partner APIs (preferred when available; supported
  through file/JSONL import).

## R2. Scoring model

- **Decision**: Expert-weighted indicators combined in log-odds with category
  caps, prior −2.0, logistic transform, clamp to 1–99.
- **Rationale**: Explainable per indicator; deterministic; works without
  labelled data; directly upgradeable to a fitted logistic regression later
  (same functional form, so the reports stay comparable).
- **Alternatives**: Supervised classifier on EMSCAD-style corpora (deferred
  to feature 002, once labelled, licence-compatible data is gathered); LLM
  judgement (rejected for v1: non-deterministic and hard to cite).

## R3. Indicator evidence base

Weights are informed by public consumer-protection guidance on employment
scams, chiefly:

- US Federal Trade Commission consumer advice on job scams and fake-cheque
  scams: employers do not ask you to pay for jobs, equipment or training;
  cheque-overpayment and "send the rest back" patterns; requests for gift
  cards, crypto or wire transfers.
- FBI Internet Crime Complaint Center public service announcements on
  employment scams, reshipping (package-forwarding) mules and fake recruiters
  on messaging apps.
- Better Business Bureau scam-tracker reports and job-scam studies: "no
  interview", personal email domains, encrypted chat apps, look-alike company
  domains.

Relative strengths: payment demands and cheque schemes are the strongest
single signals (+2.0 to +2.5); identity/infrastructure mismatches are moderate
(+0.8 to +2.5 for look-alike brands); stylistic cues are weak (+0.4 to +0.6).
Legitimacy signals are deliberately modest (−0.8 to −1.0, capped at −3.0),
because real companies are often impersonated.

## R4. OSINT sources

| Source | Why | Access |
|---|---|---|
| RDAP (via rdap.org bootstrap) | Standard, structured successor to WHOIS; gives registration dates | Free, no key |
| DNS MX | Whether a domain can host company mail | System resolver |
| Company website | Basic existence check | robots.txt respected |
| SEC EDGAR `company_tickers.json` | Authoritative list of US-registered filers | Free; contact in User-Agent required by SEC fair-access policy |
| OpenCorporates | Global company registries | API token required → optional |

Rejected: social-media profile scraping of recruiters (personal data,
platform ToS); paid people-search services (privacy); reverse-image search
(no stable free API; roadmap).

## R5. Dependencies

| Need | Choice | Rejected alternative |
|---|---|---|
| HTTP | httpx: timeouts, redirects, `MockTransport` for offline tests | requests (no built-in mock transport) |
| DNS MX | dnspython: the standard library cannot query MX | — |
| HTML | stdlib `html.parser` | BeautifulSoup/lxml (extra dependency, not needed for JSON-LD) |
| Cache | stdlib `sqlite3` | diskcache/redis |
| Domains | Small built-in suffix list | `tldextract` (downloads the PSL at runtime; documented limitation instead) |

## R6. Submission to Indeed

- **Decision**: Produce a ≤ 1,500-character text for the on-site *Report job*
  flow and full reports to attach on request; no automation.
- **Rationale**: No known public reporting API; automated mass-reporting is
  abusive; human verification limits defamation risk.

## R7. Documentation freshness

- **Decision**: Docs in the repository, generated reference pages, per-page
  owner and review date enforced by CI and a weekly schedule, docs-impact rule
  on MRs, link checks, spec-to-test traceability.
- **Alternatives**: Editing the wiki directly (rejected: unreviewed and
  diverges between GitLab and GitHub); a docs site generator (possible later;
  the same Markdown sources would feed it).
