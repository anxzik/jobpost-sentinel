#!/usr/bin/env bash
# Publish docs/wiki/ to a GitLab or GitHub wiki repository.
#
#   tools/sync_wiki.sh <wiki-git-url> <repo-blob-base-url> <edit-base-url> [home-page-name]
#
#   wiki-git-url        e.g. https://oauth2:TOKEN@gitlab.com/group/project.wiki.git
#   repo-blob-base-url  e.g. https://gitlab.com/group/project/-/blob/main
#   edit-base-url       e.g. https://gitlab.com/group/project/-/edit/main/docs/wiki
#   home-page-name      "home" for GitLab (default slug), "Home" for GitHub (default)
#
# The wiki is fully replaced by docs/wiki/, so edits made in the wiki UI are
# overwritten: the repository is the single source of truth.
set -euo pipefail

WIKI_URL="${1:?wiki git url required}"
BLOB_BASE="${2:?repository blob base url required}"
EDIT_BASE="${3:?edit base url required}"
HOME_NAME="${4:-Home}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# Never print the URL: it contains a token.
git clone -q --depth 1 "$WIKI_URL" "$WORK/wiki" 2>/dev/null || {
  echo "could not clone the wiki repository (does the wiki exist and does the token have write access?)" >&2
  exit 1
}

find "$WORK/wiki" -maxdepth 1 -type f -name '*.md' -delete
cp "$ROOT"/docs/wiki/*.md "$WORK/wiki/"

cd "$WORK/wiki"
if [ "$HOME_NAME" != "Home" ]; then
  mv Home.md "${HOME_NAME}.md"
  [ -f _Sidebar.md ] && mv _Sidebar.md _sidebar.md
fi

for page in *.md; do
  source_name="$page"
  [ "$page" = "${HOME_NAME}.md" ] && source_name="Home.md"
  [ "$page" = "_sidebar.md" ] && source_name="_Sidebar.md"
  # Repository-relative links become absolute links into the repository.
  sed -i -E \
    -e "s#\]\(\.\./\.\./([^)]+)\)#](${BLOB_BASE}/\1)#g" \
    -e "s#\]\(\.\./([^)]+)\)#](${BLOB_BASE}/docs/\1)#g" \
    "$page"
  if [ "$HOME_NAME" != "Home" ]; then
    sed -i -E "s#\]\(Home(\#[^)]*)?\)#](${HOME_NAME}\1)#g" "$page"
  fi
  case "$page" in
    _*) ;; # no footer on sidebar/footer pages
    *)
      printf '\n---\n_This page is published from [`docs/wiki/%s`](%s/%s) in the repository. Edit it there with a merge request; changes made directly in this wiki are overwritten on the next publish._\n' \
        "$source_name" "$EDIT_BASE" "$source_name" >>"$page"
      ;;
  esac
done

git add -A
if git diff --cached --quiet; then
  echo "wiki already up to date"
  exit 0
fi
git -c user.name="wiki-bot" -c user.email="wiki-bot@users.noreply.invalid" \
  commit -q -m "Publish docs/wiki from ${CI_COMMIT_SHORT_SHA:-${GITHUB_SHA:-local}}"
git push -q origin HEAD 2>/dev/null || { echo "push to wiki failed" >&2; exit 1; }
echo "wiki published ($(git rev-parse --short HEAD))"
