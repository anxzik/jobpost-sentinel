# Data Model: Job Fraud Detection

Implemented as dataclasses in `src/jobpost_sentinel/models.py`.

## JobPosting

| Field | Type | Notes |
|---|---|---|
| source_url | str | Posting URL, or `file://` URI for saved pages |
| title, company, location, salary, description, date_posted | str | From JSON-LD when present |
| company_website | str | `hiringOrganization.sameAs`/`url` |
| emails, phones, links | list[str] | Extracted from the description; board-internal links dropped |
| retrieved_at | str (ISO-8601 UTC) | When the posting was read |
| truncated | bool | Description cut at 100,000 characters |

## Source

`label`, `url`, `retrieved_at`. Every Finding has ≥ 1.

## Finding

| Field | Notes |
|---|---|
| indicator_id | Key in the indicator registry |
| title, category, weight | Copied from the registry at analysis time |
| evidence | Quoted text or observed value |
| sources | list[Source], non-empty to be scored |

## OsintResult

`provider`, `target`, `status` (`ok` · `unavailable` · `skipped` · `not_applicable`),
`summary`, `data` (provider-specific, e.g. `age_days`, `mx`), optional `source`.

State rules: `unavailable` lowers confidence, not the score; `skipped` is used
for offline mode, missing keys and robots refusals; `not_applicable` when the
posting has nothing to check.

## Contribution

`indicator_id`, `title`, `log_odds` (after de-duplication and category caps).

## Assessment

`posting`, `score` (1–99), `band`, `confidence`, `findings`, `osint`,
`contributions`, `explanation`, `model_version`, `generated_at`.

## Indicator (static registry)

`id`, `title`, `category`, `weight` (log-odds), `rationale`, `kind`
(`text`/`osint`), `patterns` (regex, text indicators only). Registry-wide:
`CATEGORY_CAPS`, `PRIOR_LOG_ODDS`, `BANDS`, `MODEL_VERSION`.

## Relationships

```text
JobPosting 1 ── * Finding * ── 1 Indicator
JobPosting 1 ── * OsintResult
Finding    1 ── * Source
Assessment 1 ── 1 JobPosting, * Finding, * OsintResult, * Contribution
```
