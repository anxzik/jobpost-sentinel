<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=90 -->

# Report Format

All formats come from one data structure, so they never disagree.

## report.md / report.html

| Section | Contents |
|---|---|
| Header | Score `NN/100`, band, confidence, generation time, tool and model versions, and the scale (0 = very highly unlikely, 100 = extremely highly likely) |
| Summary | The plain-language explanation: baseline, strongest raising and lowering indicators with their log-odds |
| Posting | URL, company, location, salary, date, website, emails, phones, retrieval time |
| Findings | One subsection per indicator: id, category, weight, applied weight (after caps), quoted evidence, sources with retrieval times |
| Investigation results (OSINT) | One row per check: provider, target, status, result, source link |
| How this score was calculated | Method text plus a table of every applied contribution and the prior |
| Disclaimer | Indicator-based estimate, not a finding of fact |

The HTML version is self-contained (no scripts, no external assets) and every
value is HTML-escaped, so it is safe to open even when the posting contains
hostile markup.

## report.json

Machine-readable and validated in CI against the JSON Schema
[`report.schema.json`](../../specs/001-job-fraud-detection/contracts/report.schema.json).
Top-level fields:

```json
{
  "schema_version": "1.0",
  "tool": {"name": "jobpost-sentinel", "version": "0.1.0"},
  "model_version": "1.0.0",
  "generated_at": "2026-12-17T16:43:48Z",
  "score": 99,
  "band": "Very likely",
  "confidence": "Low (offline: text analysis only, no OSINT cross-checks)",
  "explanation": "…",
  "posting": {"source_url": "…", "title": "…", "company": "…", "…": "…"},
  "findings": [{"indicator_id": "check_or_overpayment", "weight": 2.5, "evidence": "…",
                "sources": [{"label": "…", "url": "…", "retrieved_at": "…"}]}],
  "contributions": [{"indicator_id": "check_or_overpayment", "log_odds": 2.22}],
  "osint": [{"provider": "rdap", "target": "example.com", "status": "ok", "summary": "…",
             "data": {"age_days": 12}, "source": {"label": "…", "url": "…", "retrieved_at": "…"}}],
  "methodology": "…",
  "disclaimer": "…"
}
```

Compatibility rule: adding optional fields is a minor change; removing or
renaming fields requires a new `schema_version` and a CHANGELOG entry marked
**BREAKING**.

## submission.txt

A short text (≤ 1,500 characters) for Indeed's report form. It starts with
`REQUIRES HUMAN REVIEW BEFORE SENDING` and contains the posting URL, the
score, band and confidence, up to four main reasons and up to three source
links. It is written only when the score meets `--threshold` (default 60) or
when `--force-submission-packet` is given. See
[Submitting Reports to Indeed](Submitting-Reports-to-Indeed).

## index.md / index.csv (batch runs)

One row per posting, sorted by score (highest first), with a relative link
to each report.
