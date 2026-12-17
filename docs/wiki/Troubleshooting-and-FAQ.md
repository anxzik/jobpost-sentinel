<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=120 -->

# Troubleshooting and FAQ

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `skipped …: robots.txt disallows …` | The site forbids automated access to that URL | Expected. Use file input for postings obtained through permitted means. Do not try to work around it. |
| `…: HTTP 403; stopping requests to this host` or `CAPTCHA or bot challenge` | The site blocked the crawler | Expected; the crawler will not retry. Use file input. |
| `sec-edgar … skipped (set JPS_CONTACT_EMAIL …)` | The SEC requires a contact in the User-Agent | `export JPS_CONTACT_EMAIL=you@org.example` |
| `opencorporates … skipped (no API key)` | No token configured | Set `OPENCORPORATES_API_TOKEN`, or ignore. It is optional. |
| Confidence is always *Low* | `--offline`, or the network blocks the OSINT hosts | Allow `rdap.org`, `www.sec.gov`, `api.opencorporates.com` and DNS |
| `dns-mx … unavailable` | No DNS resolver reachable | Check `/etc/resolv.conf` or the corporate proxy |
| Re-running gives an identical, outdated answer | Cached OSINT results | `jobpost-sentinel cache purge` or `--cache-ttl 0` |
| `no postings to analyse` (exit 2) | No inputs, or every URL was refused or blocked | Check the stderr lines above it |
| Non-English posting scores low | Text rules are English-only | Known limitation; see the roadmap |

## FAQ

**Is a score of 95 proof of fraud?**
No. It means many independent fraud indicators were observed. Read the
sources; legitimate employers sometimes write badly or use personal emails.

**Why can a posting from a real company score high?**
Scammers impersonate real companies. `registry_match` shows the *named*
company exists; look-alike domains, free-mail contacts and payment requests
show the *posting* is suspicious.

**Why doesn't it submit to Indeed automatically?**
There is no public reporting API, automated reporting can harm legitimate
employers, and the constitution requires human review. See
[Submitting Reports to Indeed](Submitting-Reports-to-Indeed).

**Can I add my own indicator?**
Yes. See [Architecture](Architecture#extension-points) and open an MR on GitLab.

**Why GitLab first and GitHub as a mirror?**
One source of truth avoids split issues and divergent branches. See
[CI/CD and Mirroring](CI-CD-and-Mirroring).

**I found a page that's wrong.**
Edit `docs/wiki/<Page>.md` in a merge request. Don't edit the wiki UI, because
the next publish overwrites it. See [Documentation Maintenance](Documentation-Maintenance).
