#!/usr/bin/env bash
# Check how many open unattended draft PRs are currently waiting for human
# review across the fleet so scheduled runs stop piling up drafts when the
# queue is full.
#
# Usage:
#   check-queue.sh [--max <N>] [--scope steward|all] [--owner <org>]...
#
# Exit codes:
#   0  Queue has room (below --max)
#   1  Queue is full (at or above --max): do not open more --draft PRs
#   2  Usage, truncation preventing proof of room, or GitHub API error (fail closed)
set -euo pipefail

max_queue=5
scope="steward"
owners=()

while [ "$#" -gt 0 ]; do
  case "$1" in
    --max)
      [ "$#" -ge 2 ] || { echo "Missing value for --max" >&2; exit 2; }
      max_queue=$2
      shift 2
      ;;
    --scope)
      [ "$#" -ge 2 ] || { echo "Missing value for --scope" >&2; exit 2; }
      scope=$2
      shift 2
      ;;
    --owner)
      [ "$#" -ge 2 ] || { echo "Missing value for --owner" >&2; exit 2; }
      owners+=("$2")
      shift 2
      ;;
    -h|--help)
      sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

case "$max_queue" in
  ''|*[!0-9]*)
    echo "Invalid --max: $max_queue" >&2
    exit 2
    ;;
esac

case "$scope" in
  steward|all) ;;
  *)
    echo "Invalid --scope: $scope (expected steward or all)" >&2
    exit 2
    ;;
esac

if [ "${#owners[@]}" -eq 0 ]; then
  owners=(kleinbem kleinbem-dev)
fi

command -v gh >/dev/null 2>&1 || { echo "gh CLI is required." >&2; exit 2; }
command -v jq >/dev/null 2>&1 || { echo "jq is required." >&2; exit 2; }

owner_args=()
for o in "${owners[@]}"; do
  owner_args+=(--owner "$o")
done

fetch_limit=200
if [ "$max_queue" -ge "$fetch_limit" ]; then
  fetch_limit=$((max_queue + 1))
fi
if [ "$fetch_limit" -gt 1000 ]; then
  fetch_limit=1000
fi

json=$(gh search prs "${owner_args[@]}" --state open --draft --limit "$fetch_limit" \
  --json repository,number,title,url,body,labels) || {
  echo "Failed to query open draft PRs." >&2
  exit 2
}

raw_count=$(printf '%s\n' "$json" | jq 'length') || {
  echo "Failed to parse open draft PRs JSON." >&2
  exit 2
}

if [ "$scope" = "steward" ]; then
  filtered=$(printf '%s\n' "$json" | jq '[.[] | select(
    ((((.title // "") + "\n" + (.body // "")) | test("cr-findings|steward"; "i"))
    or any(.labels[]?; .name == "cr-findings"))
  )]') || {
    echo "Failed to filter steward draft PRs." >&2
    exit 2
  }
else
  filtered=$json
fi

count=$(printf '%s\n' "$filtered" | jq 'length')
echo "Open ${scope} draft PRs across ${owners[*]}: $count (cap $max_queue)"

if [ "$count" -gt 0 ]; then
  printf '%s\n' "$filtered" | jq -r '.[] | "  \(.repository.nameWithOwner)#\(.number)  \(.title)  \(.url)"'
fi

if [ "$count" -ge "$max_queue" ]; then
  echo "Review queue full: skip repos/findings that require --draft until the queue drains."
  exit 1
fi

if [ "$raw_count" -ge "$fetch_limit" ]; then
  echo "Open draft search hit limit ($fetch_limit); cannot prove ${scope} queue is below cap ($max_queue)." >&2
  exit 2
fi

exit 0
