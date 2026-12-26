#!/usr/bin/env bash
# List qualifying open GitHub issues for an unattended run (oldest first) and
# report fleet draft-queue capacity. Adapted from ArjanCodes/agent-baseline
# pick.sh (MIT) for jj workspaces and kleinbem org conventions.
#
# An issue qualifies when it is open, authored by OWNER/MEMBER/COLLABORATOR,
# unassigned, has none of the labels question/too-big/wontfix, and no open PR
# closes it (via closingIssuesReferences or closing keywords).
#
# Usage:
#   pick-issue.sh [--repo <owner/repo>] [--max-prs <N>] [--max-queue <N>]
#                 [--label <name>] [--skip-queue-check] [--json]
#
# Exit codes:
#   0  Success (issues printed; check queue_full / output for draft capacity)
#   2  Usage, repo detection, or GitHub API error (fail closed)
set -euo pipefail

repo=""
max_prs=2
max_queue=5
filter_label=""
skip_queue_check=0
json_output=0

while [ "$#" -gt 0 ]; do
  case "$1" in
    --repo)
      [ "$#" -ge 2 ] || { echo "Missing value for --repo" >&2; exit 2; }
      repo=$2
      shift 2
      ;;
    --max-prs)
      [ "$#" -ge 2 ] || { echo "Missing value for --max-prs" >&2; exit 2; }
      max_prs=$2
      shift 2
      ;;
    --max-queue)
      [ "$#" -ge 2 ] || { echo "Missing value for --max-queue" >&2; exit 2; }
      max_queue=$2
      shift 2
      ;;
    --label)
      [ "$#" -ge 2 ] || { echo "Missing value for --label" >&2; exit 2; }
      filter_label=$2
      shift 2
      ;;
    --skip-queue-check)
      skip_queue_check=1
      shift
      ;;
    --json)
      json_output=1
      shift
      ;;
    -h|--help)
      sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

for pair in "max-prs:$max_prs" "max-queue:$max_queue"; do
  name=${pair%%:*}
  val=${pair#*:}
  case "$val" in
    ''|*[!0-9]*)
      echo "Invalid --$name: $val" >&2
      exit 2
      ;;
  esac
done

command -v gh >/dev/null 2>&1 || { echo "gh CLI is required." >&2; exit 2; }
command -v jq >/dev/null 2>&1 || { echo "jq is required." >&2; exit 2; }

if [ -z "$repo" ]; then
  remote_url=""
  if [ -d .jj ] || jj root >/dev/null 2>&1; then
    remote_url=$(jj --no-pager git remote list 2>/dev/null | awk '$1 == "origin" { print $2; exit }' || true)
  elif git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    remote_url=$(git remote get-url origin 2>/dev/null || true)
  fi
  if [ -n "$remote_url" ]; then
    repo=$(printf '%s\n' "$remote_url" | sed -E 's/\.git$//; s#^.*[:/]([^/:]+/[^/]+)$#\1#')
  fi
fi

if ! printf '%s\n' "$repo" | grep -qE '^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$'; then
  echo "Could not determine valid owner/repo (pass --repo <owner/repo>)." >&2
  exit 2
fi

queue_status="skipped"
queue_full=false
queue_details=""

if [ "$skip_queue_check" -eq 0 ]; then
  script_dir=$(cd "$(dirname "$0")" && pwd)
  check_queue="$script_dir/../../steward-findings/scripts/check-queue.sh"
  if [ ! -x "$check_queue" ]; then
    echo "Missing check-queue.sh at $check_queue" >&2
    exit 2
  fi
  set +e
  queue_details=$("$check_queue" --scope all --max "$max_queue" 2>&1)
  q_rc=$?
  set -e
  if [ "$q_rc" -eq 0 ]; then
    queue_status="open"
    queue_full=false
  elif [ "$q_rc" -eq 1 ]; then
    queue_status="full"
    queue_full=true
  else
    echo "check-queue.sh failed (exit $q_rc):" >&2
    printf '%s\n' "$queue_details" >&2
    exit 2
  fi
fi

open_prs_json=$(gh pr list -R "$repo" --state open --limit 500 \
  --json closingIssuesReferences,title,body) || {
  echo "Failed to list open PRs for $repo." >&2
  exit 2
}

taken=$(printf '%s\n' "$open_prs_json" | jq '
  [
    .[] |
    ((.closingIssuesReferences // [])[] | .number),
    (
      ((.title // "") + " " + (.body // ""))
      | scan("(?i)\\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\\s+#([0-9]+)")
      | .[0] | tonumber
    )
  ] | unique
') || {
  echo "Failed to parse open PRs JSON." >&2
  exit 2
}

issues_json=$(gh api --paginate \
  "repos/$repo/issues?state=open&sort=created&direction=asc&per_page=100" | jq -s 'add // []') || {
  echo "Failed to list open issues for $repo." >&2
  exit 2
}

qualifying=$(printf '%s\n' "$issues_json" | jq \
  --argjson taken "$taken" \
  --arg filter_label "$filter_label" '
  [
    .[]
    | select(has("pull_request") | not)
    | select(.author_association | IN("OWNER", "MEMBER", "COLLABORATOR"))
    | select((.assignees // [] | length) == 0)
    | select([(.labels // [])[].name] | any(IN("question", "too-big", "wontfix")) | not)
    | select($filter_label == "" or ([(.labels // [])[].name] | index($filter_label) != null))
    | select(.number | IN($taken[]) | not)
    | {
        number: .number,
        title: .title,
        labels: [(.labels // [])[].name],
        automerge: ([(.labels // [])[].name] | index("automerge") != null),
        url: .html_url
      }
  ]
') || {
  echo "Failed to filter qualifying issues." >&2
  exit 2
}

if [ "$json_output" -eq 1 ]; then
  jq -n \
    --arg repo "$repo" \
    --argjson max_prs "$max_prs" \
    --argjson max_queue "$max_queue" \
    --arg queue_status "$queue_status" \
    --argjson queue_full "$queue_full" \
    --argjson issues "$qualifying" \
    '{
      repo: $repo,
      max_prs: $max_prs,
      max_queue: $max_queue,
      queue_status: $queue_status,
      queue_full: $queue_full,
      issues: $issues
    }'
  exit 0
fi

echo "Repo: $repo"
echo "PRs this run: at most $max_prs"
if [ "$queue_status" = "full" ]; then
  echo "Review queue: FULL (cap $max_queue) — take only auto-merge eligible issues"
elif [ "$queue_status" = "open" ]; then
  echo "Review queue: open (cap $max_queue)"
else
  echo "Review queue: check skipped"
fi
echo "Issues:"
count=$(printf '%s\n' "$qualifying" | jq 'length')
if [ "$count" -eq 0 ]; then
  echo "  (none)"
else
  printf '%s\n' "$qualifying" | jq -r '.[] | "  #\(.number)\t\(.title)\t\(.labels | join(","))"'
fi
