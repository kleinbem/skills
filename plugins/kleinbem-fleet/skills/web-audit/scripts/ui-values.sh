#!/usr/bin/env bash
# Count UI CSS/component values by kind, most used first, so stray one-off
# sizes, radii, timings, or hardcoded colors at the bottom of each list stand
# out (adapted from ArjanCodes/agent-baseline ui-values.sh, MIT).
# Works in both jj and git repos.
#
# Usage:
#   ui-values.sh [path...]
set -euo pipefail

if [ "$#" -gt 0 ] && { [ "$1" = "-h" ] || [ "$1" = "--help" ]; }; then
  sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi

write_tracked_nul() {
  local out=$1
  shift
  if [ -d .jj ] || jj root >/dev/null 2>&1; then
    local listed
    if [ "$#" -gt 0 ]; then
      listed=$(jj --no-pager file list "$@") || { echo "jj file list failed." >&2; exit 2; }
    else
      listed=$(jj --no-pager file list) || { echo "jj file list failed." >&2; exit 2; }
    fi
    if [ -n "$listed" ]; then
      printf '%s\n' "$listed" | tr '\n' '\0' >"$out"
    else
      : >"$out"
    fi
  elif git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    if ! git -c core.quotepath=off ls-files -z -- "$@" >"$out"; then
      echo "git ls-files failed." >&2
      exit 2
    fi
  else
    echo "Not inside a jj or git repository." >&2
    exit 2
  fi
}

raw_list=$(mktemp)
list=$(mktemp)
trap 'rm -f "$raw_list" "$list"' EXIT

write_tracked_nul "$raw_list" "$@"

if [ -s "$raw_list" ]; then
  grep -zE '\.(css|scss|sass|less|styl|vue|svelte|astro|html|jsx|tsx|js|ts)$' \
    <"$raw_list" >"$list" || true
fi

if [ ! -s "$list" ]; then
  echo "No style or component files found." >&2
  exit 1
fi

count() {
  local title=$1
  local pattern=$2
  local strip_re=$3
  local exclude_re=${4:-'^$'}
  echo "== $title"
  local out
  out=$(xargs -0 grep -ohiE -- "$pattern" <"$list" 2>/dev/null \
    | grep -viE -- "$exclude_re" \
    | sed -E "s/$strip_re//; s/^[[:space:]]+//; s/[[:space:]]+$//" \
    | tr -s ' ' \
    | grep -v '^$' \
    | sort \
    | uniq -c \
    | sort -rn || true)
  if [ -n "$out" ]; then
    printf '%s\n' "$out"
  else
    echo "  (none)"
  fi
}

count "font sizes" 'font-size:[^;}"]+' '^font-size: *'
count "font weights" 'font-weight:[^;}"]+' '^font-weight: *'
count "corner radii" 'border-radius:[^;}"]+' '^border-radius: *'
count "shadows" 'box-shadow:[^;}"]+' '^box-shadow: *'
count "transitions" '(transition|animation)(-duration)?:[^;}"]+' '^(transition|animation)(-duration)?: *'
count "gaps and spacing" '(gap|padding|margin)(-[a-z]+)?:[^;}"]+' '^'
count "widths, heights, and icon sizes" '(^|[^-a-z])(width|height|size)(:|=)[[:space:]]*[^;}" ]+' '^[^a-z]*'
# Skip HTML id anchors (href="#cafe") and CSS id selectors (#fade {).
count "literal colours" '(href=)?(^|[^.A-Za-z0-9_$#])#[0-9a-fA-F]{3,8}\b( *\{)?|(rgb|hsl)a?\([^)]*\)' '^[^#rh]*' '^href=|\{$'
