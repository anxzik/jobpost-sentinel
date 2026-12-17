# Feature Specification: Job Fraud Detection and Evidence Reporting

**Feature Branch**: `001-job-fraud-detection`

**Created**: 2026-12-17

**Status**: Approved for implementation

**Input**: User description: "Create a security crawler that crawls Indeed and searches for scammers and fake jobs by analysing the description and cross-referencing the details with what is publicly available using OSINT. It should create a document that will be submitted to Indeed with a score (0 = very highly unlikely, 100 = extremely highly likely), the investigation results, and a short explanation of why and how the decision was made, with sources."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Score a single job posting (Priority: P1)

A trust-and-safety analyst (or a cautious job seeker) has one Indeed posting
they suspect. They give the tool the posting's URL or a saved copy of it and
get back a report: a 0–100 fraud-likelihood score, the indicators found, the
OSINT checks run with their sources, and a short explanation.

**Why this priority**: This is the core value. Everything else (batch crawling,
submission packaging) builds on scoring one posting well.

**Independent Test**: Run `jobpost-sentinel analyze --input examples/postings/obvious_scam.json --offline`
and check that it writes a Markdown and JSON report with a score ≥ 70, at
least three cited indicators, and the methodology explanation.

**Acceptance Scenarios**:

1. **Given** a saved posting asking for an upfront "equipment fee" and contact over Telegram, **When** the analyst runs `analyze`, **Then** the report scores it ≥ 70 and lists both indicators with the quoted text that triggered them.
2. **Given** a posting from a long-established company with a matching corporate email domain and ordinary wording, **When** the analyst runs `analyze`, **Then** the score is ≤ 30.
3. **Given** any posting, **When** a report is produced, **Then** every scored indicator cites its source (the posting itself, or an OSINT URL with retrieval time).

---

### User Story 2 - Cross-reference with OSINT (Priority: P1)

The analyst wants the tool to check the facts a posting claims: does the
company's website exist and how old is its domain, does the contact email's
domain accept mail and match the company, is the company in a public registry,
and is the same description posted elsewhere under other company names.

**Why this priority**: Text patterns alone give false positives; OSINT evidence
is what makes a report credible to Indeed's reviewers.

**Independent Test**: With mocked RDAP/DNS/HTTP responses, a posting whose
"company site" was registered 12 days ago produces a `domain_recently_registered`
finding that cites the RDAP URL.

**Acceptance Scenarios**:

1. **Given** a posting whose email domain is a free webmail provider while it claims to be a large corporation, **When** analysed, **Then** a `freemail_for_corporate_claim` finding appears.
2. **Given** an OSINT provider times out, **When** analysed, **Then** the report still completes, marks that check as `unavailable`, and lowers the stated confidence rather than the score.
3. **Given** an optional provider needs an API key that is not configured, **When** analysed, **Then** that provider is listed as `skipped (no API key)`.

---

### User Story 3 - Polite crawling of Indeed (Priority: P2)

The analyst gives a list of posting URLs or a search URL, and the tool fetches
them politely, analysing each one, and writes one report per posting plus a
summary index sorted by score.

**Why this priority**: Batch use is valuable but only after single-posting
scoring is trustworthy.

**Independent Test**: With a mocked site whose `robots.txt` disallows `/jobs`,
crawling a `/jobs?q=` URL is refused with a clear message, while an allowed
`/viewjob?jk=` URL is fetched after the configured delay.

**Acceptance Scenarios**:

1. **Given** `robots.txt` disallows a URL, **When** the crawler is asked to fetch it, **Then** it refuses, logs why and fetches nothing.
2. **Given** several allowed URLs, **When** crawling, **Then** requests to the same host are spaced by at least the configured delay (default 5 s).
3. **Given** a page that needs login or shows a CAPTCHA, **When** fetched, **Then** the crawler stops for that host and reports the block rather than retrying aggressively.

---

### User Story 4 - Package a report for submission to Indeed (Priority: P2)

For postings at or above a threshold, the analyst wants a ready-to-send
submission packet: a concise summary suitable for Indeed's "Report job" form
and a full evidence document to attach or link.

**Why this priority**: Turns analysis into action, but must stay manual.

**Independent Test**: `jobpost-sentinel analyze ... --format all` produces
`report.md`, `report.json`, `report.html` and `submission.txt`; the
submission text is ≤ 1,500 characters and includes score, top reasons and the
posting URL.

**Acceptance Scenarios**:

1. **Given** a score ≥ the submission threshold (default 60), **When** reports are written, **Then** a `submission.txt` is produced and marked "requires human review before sending".
2. **Given** a score below the threshold, **When** reports are written, **Then** no submission text is produced unless `--force-submission-packet` is passed.

---

### Edge Cases

- Posting has no company website or email: OSINT checks that need them are recorded as `not_applicable`, not as failures.
- Posting text is in a language other than English: text rules may not fire; the report states that the text analysis is English-only.
- The same posting is analysed twice: identical inputs and cached OSINT answers give the identical score (determinism).
- Very long descriptions (> 100 kB) are truncated for analysis, and the report says so.
- Domain is an IDN/punycode or a look-alike of a known brand (e.g. `arnazon-careers.com`): flagged as a possible impersonation.
- Network entirely unavailable: `--offline` mode runs text analysis only and says so.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST accept a job posting from an Indeed URL, a local HTML file, or a JSON/JSONL file of postings.
- **FR-002**: System MUST extract title, company, location, salary, description, contact emails, phone numbers, external URLs and posting date, preferring schema.org `JobPosting` JSON-LD when present.
- **FR-003**: System MUST analyse the description against a documented registry of fraud indicators (e.g. upfront fees, check/money-transfer schemes, off-platform messaging, requests for SSN/bank details before hire, unrealistic pay, urgency pressure, no-interview hiring).
- **FR-004**: System MUST run OSINT checks: domain registration age (RDAP), mail exchange records (DNS MX), company website reachability, email-domain/company consistency, free-mail use, look-alike domain detection, and public company registry lookup (SEC EDGAR; OpenCorporates when a key is configured).
- **FR-005**: System MUST compute a deterministic fraud-likelihood score from 0 to 100 using weighted indicators combined in log-odds space, and assign a band (Very unlikely, Unlikely, Uncertain, Likely, Very likely).
- **FR-006**: System MUST state a confidence level based on how many OSINT checks completed, separately from the score.
- **FR-007**: System MUST produce reports in Markdown, JSON (validated against `contracts/report.schema.json`) and HTML, each containing the score, band, findings with evidence and sources, OSINT results, explanation and disclaimer.
- **FR-008**: Every finding MUST carry at least one source (posting URL/section or OSINT URL) with a retrieval timestamp.
- **FR-009**: Crawler MUST obey `robots.txt`, enforce a per-host delay (default 5 s), send an honest User-Agent, and stop on login walls or CAPTCHAs.
- **FR-010**: System MUST NOT submit reports automatically; it MAY produce a submission packet for manual use when the score meets a configurable threshold.
- **FR-011**: System MUST generate a plain-language explanation naming the top contributing indicators and how the score was calculated.
- **FR-012**: System MUST cache OSINT responses locally with a configurable TTL and provide a command to purge the cache.
- **FR-013**: System MUST read API keys only from environment variables and never write them to reports or logs.
- **FR-014**: System MUST support an offline mode that skips all network access.
- **FR-015**: System MUST produce a batch summary index (Markdown and CSV) sorted by score when analysing several postings.

### Key Entities

- **JobPosting**: one advert: source URL, title, company, location, salary text, description, contacts, external links, retrieved-at.
- **Finding**: one observed indicator: id, category, weight, observed evidence (quote or value), sources.
- **OsintResult**: one check run: provider, target, status (`ok`, `unavailable`, `skipped`, `not_applicable`), data, source URL, retrieved-at.
- **Assessment**: score, band, confidence, findings, OSINT results, explanation.
- **Report**: rendered Assessment plus posting metadata, methodology and disclaimer; optional submission packet.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the bundled labelled sample set, every known-scam posting scores ≥ 60 and every known-legitimate posting scores ≤ 40.
- **SC-002**: A single posting is analysed in under 30 s with network, under 1 s offline.
- **SC-003**: 100 % of scored findings in a report have a cited source (checked by tests).
- **SC-004**: An analyst unfamiliar with the tool can explain from the report alone why a posting got its score (checked in review with the explanation section).
- **SC-005**: Zero requests are made to a robots-disallowed URL (checked by tests).

## Assumptions

- Indeed offers no public API for reporting fraud, so submission is manual through the "Report job" link on the posting or Indeed's support channels.
- Indeed's Terms of Service restrict automated access; the operator is responsible for having permission. The crawler defaults to the most conservative behaviour (robots.txt, 5 s delay, single concurrent request) and supports file-based input for postings obtained by other permitted means.
- Text analysis is English-only in v1.
- The scoring weights are expert-assigned priors in v1, to be calibrated against labelled data in a later feature.
