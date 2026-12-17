#!/usr/bin/env bash
# Configure GitLab's built-in push mirror to GitHub (one-off, run by a maintainer).
#
#   GITLAB_TOKEN=... GITHUB_TOKEN=... tools/setup_mirror.sh <gitlab-project-path> <github-owner/repo>
#
# GITLAB_TOKEN: GitLab token with the `api` scope and Maintainer role on the project.
# GITHUB_TOKEN: fine-grained GitHub token for that one repository, Contents: read & write.
# Tokens are read from the environment and never echoed.
set -euo pipefail

GITLAB_PROJECT="${1:?gitlab project path, e.g. my-group/jobpost-sentinel}"
GITHUB_REPO="${2:?github owner/repo, e.g. my-org/jobpost-sentinel}"
GITLAB_HOST="${GITLAB_HOST:-git.architsec.com}"
: "${GITLAB_TOKEN:?set GITLAB_TOKEN}"
: "${GITHUB_TOKEN:?set GITHUB_TOKEN}"

project_id="$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$GITLAB_PROJECT")"

curl -sf --request POST \
  --header "PRIVATE-TOKEN: ${GITLAB_TOKEN}" \
  --data-urlencode "url=https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPO}.git" \
  --data "enabled=true" \
  --data "only_protected_branches=true" \
  --data "keep_divergent_refs=false" \
  "https://${GITLAB_HOST}/api/v4/projects/${project_id}/remote_mirrors" >/dev/null

echo "push mirror ${GITLAB_PROJECT} -> github.com/${GITHUB_REPO} configured"
