#!/usr/bin/env bash
# Deterministic PR gate for unattended steward-findings runs (adapted from
# ArjanCodes/agent-baseline classify.sh, MIT). Works in both jj workspaces
# (including .ws workspaces with no .git) and plain git repos.
#
# Usage:
#   classify-diff.sh [--base <rev>] [--max-lines <N>] [--repo <owner/repo>]
#
# Exit codes:
#   0  Eligible for ready PR + --auto --squash (after cr-review and pr-wait)
#   1  Must open as --draft without auto-merge (reasons printed to stdout)
#   2  Usage, dirty git tree, or VCS error (fail closed)
set -euo pipefail

base=""
max_lines=150
repo=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --base)
      [ "$#" -ge 2 ] || { echo "Missing value for --base" >&2; exit 2; }
      base=$2
      shift 2
      ;;
    --max-lines)
      [ "$#" -ge 2 ] || { echo "Missing value for --max-lines" >&2; exit 2; }
      max_lines=$2
      shift 2
      ;;
    --repo)
      [ "$#" -ge 2 ] || { echo "Missing value for --repo" >&2; exit 2; }
      repo=$2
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

case "$max_lines" in
  ''|*[!0-9]*)
    echo "Invalid --max-lines: $max_lines" >&2
    exit 2
    ;;
esac

detect_vcs() {
  if [ -d .jj ] || jj root >/dev/null 2>&1; then
    echo jj
  elif git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo git
  else
    echo "Not inside a jj or git repository." >&2
    exit 2
  fi
}

vcs=$(detect_vcs)

if [ -z "$base" ]; then
  if [ "$vcs" = jj ]; then
    base="main@origin"
  else
    base="origin/main"
  fi
fi

if [ -z "$repo" ]; then
  remote_url=""
  if [ "$vcs" = jj ]; then
    remote_url=$(jj --no-pager git remote list 2>/dev/null | awk '$1 == "origin" { print $2; exit }' || true)
  else
    remote_url=$(git remote get-url origin 2>/dev/null || true)
  fi
  if [ -n "$remote_url" ]; then
    repo=$(printf '%s\n' "$remote_url" \
      | sed -E 's/\.git$//; s#^.*[:/]([^/:]+/[^/]+)$#\1#')
  fi
fi

# Regexes for tests (excluded from line counts AND deletion gate), lockfiles
# (excluded from line counts ONLY), and always-draft paths.
code_ext='(js|jsx|ts|tsx|mjs|cjs|mts|cts|vue|svelte|py|rb|go|rs|java|kt|kts|scala|groovy|cs|fs|swift|m|php|ex|exs|erl|clj|cljs|c|h|cc|cpp|hpp|dart|lua|sh|bats|nix)'
lockfile_re='^(.*/)?(package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|Cargo\.lock|poetry\.lock|uv\.lock|Pipfile\.lock|Gemfile\.lock|composer\.lock|go\.sum|flake\.lock)$'
test_re='(^|/)(tests|__tests__|__snapshots__)/|(^|/)(test|spec)/.*\.'"$code_ext"'$|(^|/)test_[^/]*\.py$|[._-](test|spec)\.'"$code_ext"'$'
uncounted_re="${lockfile_re}|${test_re}"

protected_path_re='^(\.github/|\.claude/|\.agents/|plugins/[^/]+/skills/|AGENTS\.md$|CLAUDE\.md$|GEMINI\.md$|flake\.nix$)|\.(tf|tfvars)$'
sensitive_path_re='(^|/)(sops|secrets?|auth|oauth|rbac|acl|firewall|nftables|iptables|tls|pki|certs?|ssh|wireguard|netbird)([./_-]|$)|(^|/)(inventory\.nix|clevis-initrd\.nix|zero-trust\.nix|persistence\.nix)$'
high_blast_repo_re='(^|/)(nix-config|nix-presets|github-config|kleinbem-secrets|openwrt-config)$'

diff_file=$(mktemp)
changed_file=$(mktemp)
deleted_file=$(mktemp)
uncountable_file=$(mktemp)
trap 'rm -f "$diff_file" "$changed_file" "$deleted_file" "$uncountable_file"' EXIT

lines=0

if [ "$vcs" = jj ]; then
  if ! jj --no-pager log -r "$base" --no-graph -T 'commit_id' >/dev/null 2>&1; then
    echo "Unknown base revset: $base" >&2
    exit 2
  fi
  from_rev="fork_point($base | @)"
  if ! jj --no-pager diff --from "$from_rev" --to @ --git >"$diff_file"; then
    echo "jj diff --git failed." >&2
    exit 2
  fi
  if ! jj --no-pager diff --from "$from_rev" --to @ --summary >"$changed_file.raw"; then
    echo "jj diff --summary failed." >&2
    exit 2
  fi
  # Treat both D and the old side of R entries as deleted (matches git --no-renames).
  awk '
    $1 == "D" { sub(/^D /, ""); print; next }
    $1 == "R" {
      sub(/^R /, "")
      line = $0
      if (line ~ /\{[^{}]* => [^{}]*\}/) {
        pre = line; sub(/\{[^{}]* => [^{}]*\}.*$/, "", pre)
        post = line; sub(/^.*\{[^{}]* => [^{}]*\}/, "", post)
        mid = line; sub(/^.*\{/, "", mid); sub(/\}.*$/, "", mid)
        split(mid, parts, " => ")
        old = pre parts[1] post; gsub(/\/\/+/, "/", old); sub(/^\/+/, "", old); print old
      } else if (line ~ / => /) {
        split(line, parts, " => "); print parts[1]
      }
    }
  ' "$changed_file.raw" | sort -u >"$deleted_file"
  # Normalize summary into plain file paths (emit both sides of renames).
  awk '
    {
      status = $1
      sub(/^[A-Z] /, "")
      if (status == "R") {
        line = $0
        if (line ~ /\{[^{}]* => [^{}]*\}/) {
          pre = line; sub(/\{[^{}]* => [^{}]*\}.*$/, "", pre)
          post = line; sub(/^.*\{[^{}]* => [^{}]*\}/, "", post)
          mid = line; sub(/^.*\{/, "", mid); sub(/\}.*$/, "", mid)
          split(mid, parts, " => ")
          old = pre parts[1] post; gsub(/\/\/+/, "/", old); sub(/^\/+/, "", old); print old
          new = pre parts[2] post; gsub(/\/\/+/, "/", new); sub(/^\/+/, "", new); print new
        } else if (line ~ / => /) {
          split(line, parts, " => ")
          print parts[1]
          print parts[2]
        } else {
          print line
        }
      } else {
        print $0
      }
    }
  ' "$changed_file.raw" | sort -u >"$changed_file"
  rm -f "$changed_file.raw"

  # Count added + removed lines outside lockfiles and tests; flag binary/suppressed diffs.
  lines=$(UNCOUNTED="$uncounted_re" UNCOUNTABLE_OUT="$uncountable_file" awk '
    /^diff --git / {
      cur = ""
      old_path = ""
      skip = 0
      # Capture fallback path from header for binary files without ---/+++ lines
      hdr = $0
      sub(/^diff --git /, "", hdr)
      hdr_path = hdr
      sub(/^"?a\//, "", hdr_path)
      sub(/"? "?b\/.*$/, "", hdr_path)
      next
    }
    /^--- "?a\// {
      old_path = $0; sub(/^--- "?a\//, "", old_path); sub(/"$/, "", old_path)
      next
    }
    /^\+\+\+ "?b\// {
      cur = $0; sub(/^\+\+\+ "?b\//, "", cur); sub(/"$/, "", cur)
      skip = (cur ~ ENVIRON["UNCOUNTED"]) ? 1 : 0
      next
    }
    /^\+\+\+ \/dev\/null$/ {
      cur = old_path
      skip = (cur ~ ENVIRON["UNCOUNTED"]) ? 1 : 0
      next
    }
    /^Binary files / || /^GIT binary patch$/ {
      target = (cur != "" ? cur : hdr_path)
      if (target != "" && !(target ~ ENVIRON["UNCOUNTED"])) {
        print target >> ENVIRON["UNCOUNTABLE_OUT"]
      }
      next
    }
    /^@@ / { next }
    !skip && cur != "" && (/^\+/ || /^-/) {
      n++
    }
    END { print n + 0 }
  ' "$diff_file")
else
  if ! git rev-parse -q --verify "$base^{commit}" >/dev/null 2>&1; then
    echo "Unknown base commit: $base" >&2
    exit 2
  fi
  if ! git_status=$(git status --porcelain); then
    echo "git status failed." >&2
    exit 2
  fi
  if [ -n "$git_status" ]; then
    echo "Working tree has uncommitted changes; commit first." >&2
    exit 2
  fi

  # Use -z (NUL-delimited, unquoted) so spaces, tabs, and non-ASCII paths never break matching.
  if ! git -c core.quotepath=off diff --no-renames --numstat -z "$base...HEAD" >"$diff_file"; then
    echo "git diff --numstat failed." >&2
    exit 2
  fi
  if ! git -c core.quotepath=off diff --no-renames --name-only -z "$base...HEAD" >"$changed_file"; then
    echo "git diff --name-only failed." >&2
    exit 2
  fi
  if ! git -c core.quotepath=off diff --no-renames --name-only --diff-filter=D -z "$base...HEAD" >"$deleted_file"; then
    echo "git diff --diff-filter=D failed." >&2
    exit 2
  fi

  while IFS= read -r -d '' entry; do
    [ -n "$entry" ] || continue
    added=${entry%%$'\t'*}
    rest=${entry#*$'\t'}
    removed=${rest%%$'\t'*}
    path=${rest#*$'\t'}
    if printf '%s' "$path" | grep -qE -- "$uncounted_re"; then
      continue
    fi
    if [ "$added" = "-" ] || [ "$removed" = "-" ]; then
      printf '%s\n' "$path" >>"$uncountable_file"
    else
      lines=$((lines + added + removed))
    fi
  done <"$diff_file"
fi

status=0
reasons=()

if [ -n "$repo" ] && printf '%s\n' "$repo" | grep -qiE "$high_blast_repo_re"; then
  reasons+=("high-blast-radius repo: $repo")
  status=1
fi

echo "Changed lines (excluding lockfiles & tests): $lines (limit $max_lines)"
if [ "$lines" -gt "$max_lines" ]; then
  reasons+=("diff size $lines exceeds limit $max_lines")
  status=1
fi

if [ -s "$uncountable_file" ]; then
  reasons+=("binary or diff-suppressed non-test files (cannot verify line count):")
  while IFS= read -r p; do
    [ -n "$p" ] && reasons+=("  $p")
  done < <(sort -u "$uncountable_file")
  status=1
fi

protected_hits=()
if [ "$vcs" = git ]; then
  while IFS= read -r -d '' p; do
    [ -n "$p" ] || continue
    if printf '%s' "$p" | grep -qE -- "$protected_path_re" || printf '%s' "$p" | grep -qiE -- "$sensitive_path_re"; then
      protected_hits+=("$p")
    fi
  done <"$changed_file"
else
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    if printf '%s' "$p" | grep -qE -- "$protected_path_re" || printf '%s' "$p" | grep -qiE -- "$sensitive_path_re"; then
      protected_hits+=("$p")
    fi
  done <"$changed_file"
fi

if [ "${#protected_hits[@]}" -gt 0 ]; then
  reasons+=("touches protected or security-sensitive paths:")
  for p in "${protected_hits[@]}"; do
    reasons+=("  $p")
  done
  status=1
fi

non_test_deletes=()
if [ "$vcs" = git ]; then
  while IFS= read -r -d '' p; do
    [ -n "$p" ] || continue
    if ! printf '%s' "$p" | grep -qE -- "$test_re"; then
      non_test_deletes+=("$p")
    fi
  done <"$deleted_file"
else
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    if ! printf '%s' "$p" | grep -qE -- "$test_re"; then
      non_test_deletes+=("$p")
    fi
  done <"$deleted_file"
fi

if [ "${#non_test_deletes[@]}" -gt 0 ]; then
  reasons+=("deletes non-test files:")
  for p in "${non_test_deletes[@]}"; do
    reasons+=("  $p")
  done
  status=1
fi

if [ "$status" -eq 0 ]; then
  echo "Gate: PASS (eligible for ready PR + --auto --squash after cr-review and pr-wait)."
else
  echo "Gate: DRAFT (open --draft without auto-merge):"
  for r in "${reasons[@]}"; do
    echo "  - $r"
  done
fi

exit "$status"
