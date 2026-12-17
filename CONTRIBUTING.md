<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=180 -->

# Contributing to JobPost Sentinel

Thank you for helping make job searching safer.

## Where to contribute

**GitLab is the source of truth.** Open issues and merge requests on the GitLab
project. The GitHub repository is a read-only mirror; pull requests there
cannot be merged.

## Ground rules

Read the [constitution](.specify/memory/constitution.md) first. In short:

1. **Evidence before accusation.** Every scored finding needs a source.
2. **Lawful, polite collection.** Never weaken robots.txt handling, rate
   limits or block detection.
3. **Human in the loop.** No automatic submission to any platform.
4. **Explainable scoring.** Weights live only in `indicators.py`; bump
   `MODEL_VERSION` when you change them.
5. **Test-first and offline.** Tests cite the requirement IDs they cover.
6. **Docs are code.** Update the wiki pages in `docs/wiki/` in the same MR.
7. **Few dependencies.**

## Workflow

1. Find or open an issue. For new behaviour, start a spec:
   `.specify/scripts/bash/create-new-feature.sh --short-name <name> "<description>"`
   (or `/speckit-specify` with a Spec Kit–enabled agent). See
   [Development Workflow](docs/wiki/Development-Workflow.md).
2. `make install`, then write a failing test, then the code.
3. `make docs` if you changed indicators or CLI flags.
4. `make check` must pass.
5. Open an MR using the template. Fill in the docs checklist.

## Sample data

Never add real postings that name real companies as scams. Use fictional
companies and reserved domains (`*.example`, RFC 2606), as in `examples/postings/`.

## Code style

black (line length 100), flake8, pylint ≥ 9.0, type hints, docstrings on public
functions, and comments that explain *why*.

## Code of conduct

See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
