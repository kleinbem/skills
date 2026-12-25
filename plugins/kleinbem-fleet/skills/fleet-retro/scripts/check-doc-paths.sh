#!/usr/bin/env bash
# Check that backticked repo-relative paths in AGENTS.md (or given Markdown
# docs) still match tracked files (adapted from ArjanCodes/agent-baseline
# check-names.sh, MIT). Works in both jj and git repos.
#
# Usage:
#   check-doc-paths.sh [doc.md ...]   (default: AGENTS.md)
#
# Exit codes:
#   0  All checked paths exist in tracked files
#   1  One or more stale paths found
#   2  Usage or VCS error
set -euo pipefail

if [ "$#" -gt 0 ] && { [ "$1" = "-h" ] || [ "$1" = "--help" ]; }; then
  sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi

docs=("$@")
if [ "${#docs[@]}" -eq 0 ]; then
  docs=(AGENTS.md)
fi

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

tracked_file=$(mktemp)
trap 'rm -f "$tracked_file"' EXIT
list_files >"$tracked_file"

status=0
set -f

for doc in "${docs[@]}"; do
  if [ ! -f "$doc" ]; then
    echo "No such file: $doc" >&2
    exit 2
  fi

  # Extract single-token backticked spans containing '/' that look like
  # repo-relative file or directory paths (skip URLs, absolute paths, home
  # paths, parent traversals, placeholders, owner/repo refs, and flags).
  # shellcheck disable=SC2016  # literal backticks match Markdown inline code
  candidates=$(grep -oE '`[^`[:space:]]+`' "$doc" | tr -d '`' | sort -u || true)
  while IFS= read -r token; do
    [ -n "$token" ] || continue
    case "$token" in
      */*) ;;
      *) continue ;;
    esac
    case "$token" in
      /*|~*|../*|-*|http://*|https://*|ssh://*|git+*) continue ;;
      *'<'*|*'>'*|*'{'*|*'}'*|*'$'*|*':'*|*'#'*|*'='*|*'|'*|*'@'*|*','*|*';'*|*'('*|*')'*) continue ;;
    esac

    # Require either trailing '/', leading '.', or a file extension so bare
    # owner/repo names (e.g. kleinbem/skills) are not misclassified as paths.
    clean=${token#./}
    base=${clean##*/}
    is_path=0
    case "$clean" in
      */|.*) is_path=1 ;;
      *)
        case "$base" in
          *.*) is_path=1 ;;
        esac
        ;;
    esac
    [ "$is_path" -eq 1 ] || continue

    # Convert glob '*' into regex '[^/]*' and check tracked files.
    if [ "${clean%/}" != "$clean" ]; then
      # Directory prefix: match any tracked file underneath.
      re="^$(printf '%s' "${clean%/}" | sed 's/[.[\^$+()|]/\\&/g; s/\*/[^\/]*/g')/"
    else
      re="^$(printf '%s' "$clean" | sed 's/[.[\^$+()|]/\\&/g; s/\*/[^\/]*/g')\$"
    fi

    if ! grep -qE -- "$re" "$tracked_file"; then
      echo "$doc: stale path: $token"
      status=1
    fi
  done <<<"$candidates"
done

exit "$status"
