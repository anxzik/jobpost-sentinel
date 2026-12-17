<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=90 -->

# Crawling Policy and Legal Considerations

*This page is guidance, not legal advice. If you run the tool for an
organisation, have your counsel review how you use it.*

## What the crawler always does

| Behaviour | Why |
|---|---|
| Reads `robots.txt` before fetching any page and **refuses** disallowed URLs | Respect the site's published rules (RFC 9309) |
| Treats a robots.txt server error or an unreachable robots.txt as "disallow everything" | Conservative RFC 9309 behaviour |
| Waits `--delay` seconds (default 5) or the site's `Crawl-delay`, whichever is longer, between requests to a host | Avoid load on the site |
| Sends one request at a time | Same |
| Identifies itself with a truthful User-Agent (`JobPostSentinel/<version> (+project URL; …)`) | Transparency |
| **Stops** contacting a host after HTTP 401/403/429, a login redirect or a CAPTCHA | Never bypass access controls |
| Never logs in, never solves CAPTCHAs, never rotates IPs or User-Agents | Same |

These behaviours are covered by tests (`tests/unit/test_net.py`) and cannot be
turned off with a flag.

## Indeed specifically

- Indeed's **Terms of Service restrict automated access** to its site, and its
  `robots.txt` disallows many paths, often including search results. Running
  the crawler against Indeed is **your responsibility**. Make sure you have
  permission (for example, as part of a partnership or research agreement)
  before crawling.
- The safest workflow needs no crawling at all: collect suspicious postings
  through permitted means (manual review, user reports, an authorised data
  feed or integration), save them as JSON or HTML, and run
  `jobpost-sentinel analyze -i …`.
- Do not use the tool to harass employers or to file reports in bulk.

## Personal data

- The tool processes only what is in the public posting and public OSINT
  sources. It does not look up individual recruiters' social media, home
  addresses or other personal profiles.
- Reports can contain names, emails and phone numbers copied from postings.
  Store them securely, share them only with the parties who need them (e.g.
  Indeed's trust-and-safety team), and delete them when no longer needed.
  Under GDPR/CCPA-style regimes, your organisation is the controller of that data.
- API keys are read from environment variables only and are never written to
  reports or logs (`FR-013`, tested).

## Defamation risk

A score is a **statistical indicator, not a statement of fact**. Every report
carries a disclaimer, and the wording deliberately describes *indicators
observed* rather than calling anyone a scammer. When you forward a report, keep
that framing. Do not publish reports about named companies without human
verification.

## Responsible disclosure

To report a vulnerability in this tool, see `SECURITY.md` in the repository.
