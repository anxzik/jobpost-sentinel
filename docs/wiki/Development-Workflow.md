<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=120 -->

# Development Workflow (Spec Kit SDLC)

The project follows **spec-driven development** with
[GitHub Spec Kit](https://github.com/github/spec-kit), scaffolded with
`specify init` (Spec Kit 1.5.x, Claude integration). Specifications are the
source of truth; code implements them, and tests prove it.

## Repository layout for the process

```text
.specify/
├── memory/constitution.md     # project principles and quality gates (v1.0.0)
├── templates/                 # spec, plan, tasks, checklist templates (from Spec Kit)
├── scripts/bash/              # create-new-feature.sh, setup-plan.sh, …
└── workflows/speckit/         # Spec Kit workflow definition
.claude/skills/speckit-*/      # agent commands: /speckit-specify, /speckit-plan, …
specs/
└── 001-job-fraud-detection/
    ├── spec.md                # user stories, FR-001…FR-015, success criteria
    ├── plan.md                # technical context, constitution check, structure
    ├── research.md            # decisions and alternatives, sources for weights
    ├── data-model.md          # entities
    ├── quickstart.md          # how to validate the feature end to end
    ├── contracts/report.schema.json
    ├── checklists/requirements.md
    └── tasks.md               # ordered, story-grouped task list
```

## The lifecycle for every change

| Step | Spec Kit command | Output | Gate |
|---|---|---|---|
| 0. Principles | `/speckit-constitution` | `constitution.md` | Amend only via MR, with a version bump |
| 1. Specify | `/speckit-specify "<what and why>"` | `specs/NNN-name/spec.md` and a branch `NNN-name` | No implementation details in the spec |
| 2. Clarify | `/speckit-clarify` | Answers recorded in the spec | No `[NEEDS CLARIFICATION]` left |
| 3. Plan | `/speckit-plan` | `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md` | Constitution check passes |
| 4. Checklist | `/speckit-checklist` | `checklists/*.md` | Requirements quality reviewed |
| 5. Tasks | `/speckit-tasks` | `tasks.md` | Tasks grouped by user story, tests first |
| 6. Analyze | `/speckit-analyze` | Consistency report | No critical inconsistencies |
| 7. Implement | `/speckit-implement` | Code and tests | CI green |
| 8. Converge | `/speckit-converge` | Remaining work appended to tasks | — |

Without an AI agent, do the same steps by hand: run
`.specify/scripts/bash/create-new-feature.sh --short-name <name> "<description>"`,
copy the templates from `.specify/templates/`, and fill them in.

## Branches and merge requests

- One feature = one branch named like its spec folder (`002-calibration`).
- Small fixes use `fix/<topic>` and do not need a new spec unless behaviour changes.
- Every MR uses the template in `.gitlab/merge_request_templates/Default.md`.
- Merge only when the pipeline is green and one maintainer has approved.
- Commit messages follow Conventional Commits (`feat(001): …`, `fix: …`, `docs: …`).

## Requirement traceability

Every `**FR-xxx**` defined in a spec must be cited by at least one test
(normally in its docstring, e.g. `"""FR-009: robots-disallowed URLs are never fetched."""`).
`tools/check_traceability.py` prints the matrix and fails CI when a
requirement is uncovered or a test cites an undefined one.

## Local commands

```bash
make install    # venv + dev dependencies
make check      # everything CI runs: lint, tests, security, docs checks
make docs       # regenerate generated wiki pages
make test       # tests with coverage
```

See also: [Testing](Testing), [Documentation Maintenance](Documentation-Maintenance),
[CI/CD and Mirroring](CI-CD-and-Mirroring).
