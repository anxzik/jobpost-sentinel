<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=90 -->

# CI/CD and Mirroring

**GitLab ([git.architsec.com/Anxzik/jobpost-sentinel](https://git.architsec.com/Anxzik/jobpost-sentinel)) is the source of truth.** All merge requests, issues and CI happen on
GitLab. GitHub holds a **read-only public mirror** that GitLab pushes to
automatically, so the project is discoverable in GitHub's cybersecurity topics.

```mermaid
flowchart LR
    Dev[Developer] -->|MR| GL[GitLab<br/>source of truth]
    GL -->|pipeline| CI[lint · test · security · docs]
    GL -->|push mirror on every push| GH[GitHub mirror<br/>read-only]
    CI -->|main only| W1[GitLab wiki]
    GH -->|Actions on push to main| W2[GitHub wiki]
    GH -->|Actions| GCI[same checks, for the badge]
```

## GitLab pipeline (`.gitlab-ci.yml`)

**Runners:** every job inherits `default: tags: [k3s, docker]`, because the
git.architsec.com shared runner (`k3s-in-cluster-kubernetes-executor`) only runs
tagged jobs. On another GitLab instance, change these tags to match its runners.

| Stage | Job | Runs on | Purpose |
|---|---|---|---|
| lint | `lint` | MRs, main | black, flake8, pylint ≥ 9.0 |
| test | `test` (parallel matrix: Python 3.10, 3.11, 3.12, 3.13) | MRs, main | pytest + coverage ≥ 85 %, JUnit and Cobertura reports |
| security | `security:bandit`, `security:pip-audit` | MRs, main, schedule | Static analysis and dependency CVEs |
| security | GitLab SAST + Secret Detection templates | MRs, main | GitLab's built-in scanners |
| docs | `docs:generated` | MRs, main | `gen_docs.py --check` |
| docs | `docs:traceability` | MRs, main | Every FR is tested |
| docs | `docs:links` | MRs, main | Internal links resolve |
| docs | `docs:freshness` | MRs, main, schedule | No page past its review date |
| docs | `docs:impact` | MRs only | Code changes need doc changes (or label `docs::not-needed`) |
| docs | `docs:external-links` | schedule | lychee checks external URLs |
| publish | `wiki:publish` | main | Push `docs/wiki/` to the GitLab wiki |
| publish | `mirror:github` | main, tags (fallback only) | Push to GitHub when built-in mirroring is not configured |
| release | `release` | tags `v*` | Build sdist/wheel and create a GitLab release |

### Scheduled pipeline (set up once)

*CI/CD → Schedules → New schedule*, weekly (e.g. Monday 06:00), branch `main`.
It runs the security and docs-freshness jobs plus the external link check, so
stale docs and newly vulnerable dependencies fail visibly **even when nobody
is committing**. GitLab emails the schedule owner when the pipeline fails.

## Setting up the GitHub mirror

### Option A – GitLab built-in push mirroring (recommended)

1. Create an **empty public** repository on GitHub (no README or licence, to avoid divergence).
2. On GitHub, create a **fine-grained personal access token** limited to that
   one repository with *Contents: Read and write* (add *Administration: Read and
   write* if the topics script should run).
3. In GitLab: *Settings → Repository → Mirroring repositories*:
   - URL: `https://github.com/<owner>/jobpost-sentinel.git`
   - Direction: **Push**, Authentication: password = the GitHub token
   - Enable **Keep divergent refs** off and **Mirror only protected branches** on.
4. Or script it: `GITLAB_TOKEN=… GITHUB_TOKEN=… tools/setup_mirror.sh <gitlab-project-path> <github-owner>/<repo>`.

### Option B – CI job fallback

Set masked, protected CI/CD variables `GITHUB_MIRROR_URL`
(`https://github.com/<owner>/<repo>.git`) and `GITHUB_MIRROR_TOKEN`. The
`mirror:github` job then pushes `main` and tags after every pipeline on `main`.
Use A or B, not both.

### Making the GitHub copy obviously a mirror

- The GitHub repository description should say *"Mirror of
  gitlab.com/<path>, where issues and merge requests are accepted"*.
- `.github/pull_request_template.md` redirects contributors to GitLab.
- Turn off GitHub Issues, or pin an issue pointing to GitLab.
- Topics (cybersecurity category): `tools/set_repo_topics.sh` sets
  `cybersecurity, osint, fraud-detection, job-scam, scam-detection,
  threat-intelligence, trust-and-safety, security-tools, python` on both
  GitLab and GitHub.

## Wiki publishing

- **GitLab:** `wiki:publish` clones `<project>.wiki.git` with a project access
  token (`WIKI_PUSH_TOKEN`, role Developer, scope `write_repository`), replaces
  the content with `docs/wiki/`, rewrites repository-relative links to
  absolute URLs, and pushes.
- **GitHub:** `.github/workflows/wiki.yml` does the same on the mirror using
  the workflow's `GITHUB_TOKEN`. Enable the wiki in the GitHub repo settings and
  create the first page once by hand, because GitHub only creates the wiki git
  repository after that.

The wiki UIs must not be edited directly: the next publish overwrites them.
Each published page carries a footer saying where to edit it.

## Releases

1. Update `CHANGELOG.md` (move *Unreleased* to the new version) and bump
   `version` in `pyproject.toml` and `src/jobpost_sentinel/__init__.py`.
2. Merge, then tag `vX.Y.Z` on `main`.
3. The `release` job builds the package and creates the GitLab release. The
   mirror carries the tag to GitHub.
