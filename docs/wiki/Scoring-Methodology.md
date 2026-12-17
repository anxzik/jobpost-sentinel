<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=90 -->

# Scoring Methodology

The score answers one question: **how likely is it that this posting is
fraudulent, given the evidence we could observe?** 0 means very highly
unlikely; 100 means extremely highly likely.

The current weights, caps, prior and bands are in the generated
[Scoring Indicators](Scoring-Indicators) page. That page is built from
`src/jobpost_sentinel/indicators.py`, which is the only place they are defined.

## Formula

```text
log_odds = PRIOR + Σ_categories clip( Σ_indicators_in_category weight , cap )
score    = clamp( round( 100 × 1 / (1 + e^(−log_odds)) ), 1, 99 )
```

1. **Indicators.** Each indicator (e.g. `upfront_payment`, `domain_recently_registered`)
   has a weight in log-odds. Positive weights are fraud signals; negative
   weights are legitimacy signals (an old domain, a company found in a registry).
2. **Each indicator counts at most once**, however often its phrase appears.
3. **Findings without a source never count** (constitution principle I).
4. **Category caps.** Indicators are grouped (payment, communication,
   identity, infrastructure, legitimacy …). The sum within a category is
   clipped to the category's cap, so five slightly different payment phrases
   cannot outweigh everything else. When a cap applies, the reduction is
   shared in proportion across that category's findings, so the
   per-indicator numbers in the report still add up.
5. **Prior.** Scoring starts from a baseline (currently −2.0 log-odds, about
   12/100). A posting with no signals either way is "Very unlikely".
6. **Logistic transform** turns log-odds into 0–100.
7. **Clamp to 1–99.** An automated, indicator-based estimate is never
   certain, so the tool does not output exactly 0 or 100.

### Worked example

A posting asks for a "$150 refundable deposit" (+2.5, payment), moves the
chat to Telegram (+1.5, communication) and uses a Gmail address (+1.2, identity):

```text
log_odds = −2.0 + 2.5 + 1.5 + 1.2 = 3.2
score    = 100 / (1 + e^−3.2) ≈ 96   → "Very likely"
```

## Bands

| Score | Band | Suggested action |
|---|---|---|
| 80–99 | Very likely | Review the sources, then report |
| 60–79 | Likely | Review carefully; report if the sources hold up |
| 40–59 | Uncertain | Investigate manually; do not report on the score alone |
| 20–39 | Unlikely | Usually no action |
| 1–19 | Very unlikely | No action |

The submission packet is produced at **60 and above** by default (`--threshold`).

## Confidence (separate from the score)

Confidence describes how complete the evidence is, not how suspicious the
posting is:

| Confidence | Meaning |
|---|---|
| High | ≥ 80 % of applicable OSINT checks completed |
| Medium | 50–79 % completed |
| Low | < 50 % completed, offline mode, or nothing to cross-check |

A failed lookup (timeout, rate limit) lowers **confidence**, never the
**score**. Missing evidence is not evidence of fraud.

## Determinism

Same input plus same OSINT answers gives the same score. OSINT answers are
cached (default 7 days), so re-running a report reproduces it. Every report
records `model_version`. Any change to weights, caps, prior or bands must bump
`MODEL_VERSION` in `indicators.py` and add a CHANGELOG entry.

## Where the weights come from

Version 1 weights are **expert-assigned priors** based on published
employment-scam guidance (FTC, FBI IC3, BBB; see
`specs/001-job-fraud-detection/research.md`). They are not yet statistically
calibrated. The [Agile Delivery Plan](Agile-Delivery-Plan) includes a
calibration epic: collect labelled postings, fit the weights with logistic
regression, and publish precision and recall.

## Known limitations

- Text rules are English-only.
- Registrable-domain detection uses a short built-in suffix list, not the full
  Public Suffix List.
- Look-alike detection covers a curated list of frequently impersonated brands
  (`osint/domains.py`), not every company.
- A legitimate company can be impersonated. `registry_match` shows that the
  *named* company exists, not that this posting comes from it.
