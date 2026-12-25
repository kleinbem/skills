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

write_tracked_nul() {
  local out=$1
  if [ -d .jj ] || jj root >/dev/null 2>&1; then
    local listed
    if ! listed=$(jj --no-pager file list); then
      echo "jj file list failed." >&2
      exit 2
    fi
    if [ -n "$listed" ]; then
      printf '%s\n' "$listed" | tr '\n' '\0' >"$out"
    else
      : >"$out"
    fi
  elif git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    if ! git -c core.quotepath=off ls-files -z >"$out"; then
      echo "git ls-files failed." >&2
      exit 2
    fi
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

raw_tmp=$(mktemp)
files_tmp=$(mktemp)
trap 'rm -f "$raw_tmp" "$files_tmp"' EXIT

write_tracked_nul "$raw_tmp"

# Exclude agent skill docs/scripts and lockfiles so pattern definitions don't self-match.
if [ -s "$raw_tmp" ]; then
  grep -zEv '^(\.agents/|plugins/[^/]+/skills/)|(^|/)(Cargo\.lock|flake\.lock|package-lock\.json|pnpm-lock\.yaml|uv\.lock|yarn\.lock)$' \
    <"$raw_tmp" >"$files_tmp" || true
fi

suppression_re='eslint-disable|@ts-(ignore|expect-error|nocheck)|# *noqa|# *type: *ignore|# *pragma: *no cover|pylint: *disable|nolint|rubocop:disable|#\[allow\(|@SuppressWarnings|biome-ignore|prettier-ignore|(^|[^A-Za-z0-9_$.])(it|test|describe)\.skip\(|(^|[^A-Za-z0-9_$.])x(it|describe)\(|pytest\.mark\.(skip|xfail)|@unittest\.skip|#\[ignore\]|t\.Skip\('

echo "== Lint & test suppressions (test-remove in a throwaway jj workspace)"
if [ -s "$files_tmp" ]; then
  hits=$(xargs -0 grep -nEHI -- "$suppression_re" <"$files_tmp" 2>/dev/null || true)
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
if ! pr_json=$(gh pr list --repo "$slug" --state merged --limit 300 \
  --json closingIssuesReferences,title,body 2>&1); then
  echo "  (failed to query merged PRs: $pr_json)"
elif ! open_json=$(gh issue list --repo "$slug" --state open --limit 500 \
  --json number,title 2>&1); then
  echo "  (failed to query open issues: $open_json)"
else
  # Only count closingIssuesReferences in this repo and unqualified or same-repo #N refs.
  merged=$(printf '%s\n' "$pr_json" | jq --arg slug "$slug" '[
    .[] |
    (.closingIssuesReferences[]? | select((.url // "") | startswith("https://github.com/" + $slug + "/")) | .number),
    (
      ((.title // "") + "\n" + (.body // ""))
      | scan("(?:^|[^A-Za-z0-9_/-])(?:" + ($slug | gsub("(?<c>[.^$|?*+()\\[\\]{}\\\\])"; "\\\(.c)")) + ")?#([0-9]+)")
      | .[0] | tonumber
    )
  ] | unique')
  open_hits=$(printf '%s\n' "$open_json" \
    | jq -r --argjson merged "$merged" '.[] | select(.number | IN($merged[])) | "  #\(.number) \(.title)"')
  if [ -n "$open_hits" ]; then
    printf '%s\n' "$open_hits"
  else
    echo "  (none)"
  fi
fi

echo
echo "== Open Dependabot alerts ($slug)"
if alerts_out=$(gh api --paginate "repos/$slug/dependabot/alerts?state=open" \
  --jq '.[] | "  \(.security_advisory.severity)  \(.dependency.package.name)  \(.dependency.manifest_path)  \(.security_advisory.summary)"' 2>&1); then
  if [ -n "$alerts_out" ]; then
    printf '%s\n' "$alerts_out"
  else
    echo "  (none)"
  fi
else
  echo "  (failed to query Dependabot alerts: $alerts_out)"
fi
