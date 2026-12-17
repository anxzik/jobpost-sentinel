#!/usr/bin/env bash
# Set the cybersecurity topics and description on GitLab and (optionally) GitHub.
#
#   GITLAB_TOKEN=... [GITHUB_TOKEN=...] tools/set_repo_topics.sh <gitlab-project-path> [github-owner/repo]
set -euo pipefail

GITLAB_PROJECT="${1:?gitlab project path}"
GITHUB_REPO="${2:-}"
GITLAB_HOST="${GITLAB_HOST:-git.architsec.com}"
TOPICS="cybersecurity,osint,fraud-detection,job-scam,scam-detection,threat-intelligence,trust-and-safety,security-tools,python"
DESCRIPTION="Detects fraudulent job postings with text analysis and OSINT, and writes scored (0-100), sourced evidence reports for manual submission to job boards."
: "${GITLAB_TOKEN:?set GITLAB_TOKEN}"

project_id="$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$GITLAB_PROJECT")"
curl -sf --request PUT --header "PRIVATE-TOKEN: ${GITLAB_TOKEN}" \
  --data-urlencode "topics=${TOPICS}" \
  --data-urlencode "description=${DESCRIPTION}" \
  "https://${GITLAB_HOST}/api/v4/projects/${project_id}" >/dev/null
echo "GitLab topics and description set"

if [ -n "$GITHUB_REPO" ]; then
  : "${GITHUB_TOKEN:?set GITHUB_TOKEN to update GitHub}"
  names="$(python3 -c 'import json, sys; print(json.dumps({"names": sys.argv[1].split(",")}))' "$TOPICS")"
  curl -sf -X PUT -H "Authorization: Bearer ${GITHUB_TOKEN}" -H "Accept: application/vnd.github+json" \
    "https://api.github.com/repos/${GITHUB_REPO}/topics" -d "$names" >/dev/null
  body="$(python3 -c 'import json, sys; print(json.dumps({"description": sys.argv[1] + " (Mirror of GitLab: issues and MRs there.)", "homepage": sys.argv[2], "has_issues": False}))' \
    "$DESCRIPTION" "https://${GITLAB_HOST}/${GITLAB_PROJECT}")"
  curl -sf -X PATCH -H "Authorization: Bearer ${GITHUB_TOKEN}" -H "Accept: application/vnd.github+json" \
    "https://api.github.com/repos/${GITHUB_REPO}" -d "$body" >/dev/null
  echo "GitHub topics and description set"
fi
