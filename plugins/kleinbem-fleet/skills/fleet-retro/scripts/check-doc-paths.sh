#!/usr/bin/env bash
# Check that backticked repo-relative paths in AGENTS.md (or given Markdown
# docs) still match tracked files (adapted from ArjanCodes/agent-baseline
# check-names.sh, MIT). Works in both jj and git repos from any subdirectory.
#
# Usage:
#   check-doc-paths.sh [doc.md ...]   (default: AGENTS.md)
#
# Exit codes:
#   0  All checked paths exist in tracked files
#   1  One or more stale paths found
#   2  Usage, read, or VCS error
set -euo pipefail

if [ "$#" -gt 0 ] && { [ "$1" = "-h" ] || [ "$1" = "--help" ]; }; then
  sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi

docs=("$@")
if [ "${#docs[@]}" -eq 0 ]; then
  docs=(AGENTS.md)
fi

list_repo_files() {
  local root=""
  if [ -d .jj ] || jj --no-pager root >/dev/null 2>&1; then
    if ! root=$(jj --no-pager root); then
      echo "jj root failed." >&2
      exit 2
    fi
    if ! (cd "$root" && jj --no-pager file list); then
      echo "jj file list failed." >&2
      exit 2
    fi
  elif root=$(git rev-parse --show-toplevel 2>/dev/null); then
    if ! git -C "$root" -c core.quotepath=off ls-files; then
      echo "git ls-files failed." >&2
      exit 2
    fi
  else
    echo "Not inside a jj or git repository." >&2
    exit 2
  fi
}

# Convert a path glob (supporting both '*' and recursive '**') into an ERE.
glob_to_ere() {
  local pat=$1
  local escaped
  escaped=$(printf '%s' "$pat" | sed 's/[.[\^$+()|?]/\\&/g')
  # Protect recursive globs with placeholders before replacing single '*'.
  escaped=$(printf '%s' "$escaped" | sed \
    -e 's@/\*\*/@/__GLOBSTAR_MID__/@g' \
    -e 's@^\*\*/@__GLOBSTAR_LEAD__@g' \
    -e 's@/\*\*$@/__GLOBSTAR_TRAIL__@g' \
    -e 's@\*\*@__GLOBSTAR_ANY__@g' \
    -e 's@\*@[^/]*@g' \
    -e 's@/__GLOBSTAR_MID__/@(/|/.*/)@g' \
    -e 's@__GLOBSTAR_LEAD__@(.*/)?@g' \
    -e 's@/__GLOBSTAR_TRAIL__@/.*@g' \
    -e 's@__GLOBSTAR_ANY__@.*@g')
  printf '%s' "$escaped"
}

tracked_file=$(mktemp)
trap 'rm -f "$tracked_file"' EXIT

if ! list_repo_files >"$tracked_file"; then
  exit 2
fi

status=0
set -f

for doc in "${docs[@]}"; do
  if [ ! -f "$doc" ]; then
    echo "No such file: $doc" >&2
    exit 2
  fi

  # Extract single-token backticked spans containing '/' that look like
  # repo-relative file or directory paths. Distinguish grep exit 1 (no matches)
  # from exit >=2 (read/option error).
  grep_rc=0
  # shellcheck disable=SC2016  # literal backticks match Markdown inline code
  raw_matches=$(grep -oE '`[^`[:space:]]+`' -- "$doc") || grep_rc=$?
  if [ "$grep_rc" -gt 1 ]; then
    echo "Failed to read document: $doc" >&2
    exit 2
  fi
  candidates=$(printf '%s\n' "$raw_matches" | tr -d '`' | sort -u)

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

    if [ "${clean%/}" != "$clean" ]; then
      # Directory prefix (including trailing /**/): match any tracked file underneath.
      trimmed=${clean%/}
      if [ "${trimmed%/**}" != "$trimmed" ]; then
        prefix_re=$(glob_to_ere "${trimmed%/**}")
        re="^${prefix_re}/"
      elif [ "$trimmed" = "**" ]; then
        re="."
      else
        re="^$(glob_to_ere "$trimmed")/"
      fi
    else
      re="^$(glob_to_ere "$clean")\$"
    fi

    if ! grep -qE -- "$re" "$tracked_file"; then
      echo "$doc: stale path: $token"
      status=1
    fi
  done <<<"$candidates"
done

exit "$status"
