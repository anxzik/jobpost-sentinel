## What and why

<!-- One or two sentences. Link the issue: Closes #123 -->

## Spec Kit references

- Spec: `specs/NNN-name/spec.md`
- Requirements / stories: FR-___, US_
- [ ] `tasks.md` updated (tasks checked off or added)

## Type of change

- [ ] Feature (new behaviour; spec updated)
- [ ] Fix
- [ ] Scoring change (`MODEL_VERSION` bumped, sample set still meets SC-001)
- [ ] Docs / process only
- [ ] Breaking change (report schema, CLI flags, scoring scale) – explain below

## Documentation (see docs/wiki/Documentation-Maintenance.md)

- [ ] Affected wiki pages updated, or this MR has the label `docs::not-needed` with a reason
- [ ] Generated pages regenerated (`make docs`)
- [ ] Hand-written pages I re-read in full have been bumped (`tools/docs_freshness.py --bump …`)
- [ ] `CHANGELOG.md` has an *Unreleased* entry

## Verification

- [ ] `make check` passes locally
- [ ] New tests cite the requirement IDs they cover
- [ ] For crawling/OSINT changes: robots.txt, rate limits and block handling unchanged or improved (constitution II)
- [ ] No secrets, personal data or real-company accusations in code, tests or samples

## Reviewer notes

<!-- Anything reviewers should look at closely. -->
