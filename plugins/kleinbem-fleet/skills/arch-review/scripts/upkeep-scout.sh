#!/usr/bin/env bash
# Read-only upkeep scout (adapted from ArjanCodes/agent-baseline upkeep.sh, MIT).
# Lists stale-suppression candidates, open issues referenced by merged PRs, and
# open Dependabot alerts. Changes nothing. Works in jj and git repos.
#
# Usage:
#   upkeep-scout.sh [--local]
set -euo pipefail

local_only=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --local)
      local_only=1
      shift
      ;;
    -h|--help)
      sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

list_files() {
  if [ -d .jj ] || jj root >/dev/null 2>&1; then
    jj --no-pager file list
  elif git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    git ls-files
  else
    echo "Not inside a jj or git repository." >&2
    exit 2
  fi
}

repo_slug() {
  local url=""
  if [ -d .jj ] || jj root >/dev/null 2>&1; then
    url=$(jj --no-pager git remote list 2>/dev/null | awk '$1 == "origin" { print $2; exit }' || true)
  elif git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    url=$(git remote get-url origin 2>/dev/null || true)
  fi
  case "$url" in
    *github.com*)
      printf '%s\n' "$url" | sed -E 's/\.git$//; s#^.*github\.com[:/]([^/:]+/[^/]+)$#\1#'
      ;;
  esac
}

files_tmp=$(mktemp)
trap 'rm -f "$files_tmp"' EXIT

# Exclude agent skill docs/scripts and lockfiles so pattern definitions don't self-match.
raw_files=$(list_files)
printf '%s\n' "$raw_files" \
  | grep -Ev '^(\.agents/|plugins/[^/]+/skills/)|(^|/)(Cargo\.lock|flake\.lock|package-lock\.json|pnpm-lock\.yaml|uv\.lock|yarn\.lock)$' \
  | tr '\n' '\0' >"$files_tmp" || true

suppression_re='eslint-disable|@ts-(ignore|expect-error|nocheck)|# *noqa|# *type: *ignore|# *pragma: *no cover|pylint: *disable|nolint|rubocop:disable|#\[allow\(|@SuppressWarnings|biome-ignore|prettier-ignore|(^|[^A-Za-z0-9_$.])(it|test|describe)\.skip\(|(^|[^A-Za-z0-9_$.])x(it|describe)\(|pytest\.mark\.(skip|xfail)|@unittest\.skip|#\[ignore\]|t\.Skip\('

echo "== Lint & test suppressions (test-remove in a throwaway jj workspace)"
if [ -s "$files_tmp" ]; then
  hits=$(xargs -0 grep -nEI -- "$suppression_re" <"$files_tmp" 2>/dev/null || true)
  if [ -n "$hits" ]; then
    printf '%s\n' "$hits"
  else
    echo "  (none)"
  fi
else
  echo "  (no tracked source files)"
fi

if [ "$local_only" -eq 1 ]; then
  exit 0
fi

slug=$(repo_slug)
if [ -z "$slug" ] || ! command -v gh >/dev/null 2>&1 || ! command -v jq >/dev/null 2>&1; then
  echo
  echo "== GitHub checks skipped (no GitHub origin remote, or gh/jq unavailable)"
  exit 0
fi

echo
echo "== Open issues referenced or closed by merged PRs ($slug)"
merged=$(gh pr list --repo "$slug" --state merged --limit 300 \
  --json closingIssuesReferences,title,body \
  --jq '[.[] | (.closingIssuesReferences[].number),
    ((.title + " " + (.body // "")) | scan("#([0-9]+)") | .[0] | tonumber)] | unique' 2>/dev/null || echo '[]')
open_hits=$(gh issue list --repo "$slug" --state open --limit 500 --json number,title 2>/dev/null \
  | jq -r --argjson merged "$merged" '.[] | select(.number | IN($merged[])) | "  #\(.number) \(.title)"' || true)
if [ -n "$open_hits" ]; then
  printf '%s\n' "$open_hits"
else
  echo "  (none)"
fi

echo
echo "== Open Dependabot alerts ($slug)"
alerts=$(gh api --paginate "repos/$slug/dependabot/alerts?state=open" \
  --jq '.[] | "  \(.security_advisory.severity)  \(.dependency.package.name)  \(.dependency.manifest_path)  \(.security_advisory.summary)"' 2>/dev/null || true)
if [ -n "$alerts" ]; then
  printf '%s\n' "$alerts"
else
  echo "  (none or alerts unavailable)"
fi
