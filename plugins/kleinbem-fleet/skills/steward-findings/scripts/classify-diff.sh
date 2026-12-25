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

# Regexes for uncounted files (lockfiles + tests) and always-draft paths.
code_ext='(js|jsx|ts|tsx|mjs|cjs|mts|cts|vue|svelte|py|rb|go|rs|java|kt|kts|scala|groovy|cs|fs|swift|m|php|ex|exs|erl|clj|cljs|c|h|cc|cpp|hpp|dart|lua|sh|bats|nix)'
uncounted_re='^(.*/)?(package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|Cargo\.lock|poetry\.lock|uv\.lock|Pipfile\.lock|Gemfile\.lock|composer\.lock|go\.sum|flake\.lock)$|(^|/)(tests|__tests__|__snapshots__)/|(^|/)(test|spec)/.*\.'"$code_ext"'$|(^|/)test_[^/]*\.py$|[._-](test|spec)\.'"$code_ext"'$'

protected_path_re='^(\.github/|\.claude/|\.agents/|plugins/[^/]+/skills/|AGENTS\.md$|CLAUDE\.md$|GEMINI\.md$|flake\.nix$)|\.tfvars?$'
sensitive_path_re='(^|/)(sops|secrets?|auth|oauth|rbac|acl|firewall|nftables|iptables|tls|pki|certs?|ssh|wireguard|netbird)([./_-]|$)'
high_blast_repo_re='(^|/)(nix-config|nix-presets|github-config|kleinbem-secrets|openwrt-config)$'

diff_file=$(mktemp)
changed_file=$(mktemp)
deleted_file=$(mktemp)
trap 'rm -f "$diff_file" "$changed_file" "$deleted_file"' EXIT

if [ "$vcs" = jj ]; then
  if ! jj --no-pager log -r "$base" --no-graph -T 'commit_id' >/dev/null 2>&1; then
    echo "Unknown base revset: $base" >&2
    exit 2
  fi
  from_rev="fork_point($base | @)"
  jj --no-pager diff --from "$from_rev" --to @ --git >"$diff_file"
  jj --no-pager diff --from "$from_rev" --to @ --summary >"$changed_file"
  awk '$1 == "D" { sub(/^D /, ""); print }' "$changed_file" >"$deleted_file"
  # Normalize summary into plain file paths (handle renames: R {a => b} or R a => b).
  awk '
    {
      status = $1
      sub(/^[A-Z] /, "")
      if (status == "R") {
        # Emit both sides by stripping braces if present
        line = $0
        if (line ~ /\{.* => .*\}/) {
          pre = line; sub(/\{.*$/, "", pre)
          post = line; sub(/^.*\}/, "", post)
          mid = line; sub(/^.*\{/, "", mid); sub(/\}.*$/, "", mid)
          split(mid, parts, " => ")
          print pre parts[1] post
          print pre parts[2] post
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
  ' "$changed_file" | sort -u >"$changed_file.paths"
  mv "$changed_file.paths" "$changed_file"
else
  if ! git rev-parse -q --verify "$base^{commit}" >/dev/null 2>&1; then
    echo "Unknown base commit: $base" >&2
    exit 2
  fi
  if [ -n "$(git status --porcelain)" ]; then
    echo "Working tree has uncommitted changes; commit first." >&2
    exit 2
  fi
  git diff --no-renames "$base...HEAD" >"$diff_file"
  git diff --no-renames --name-only "$base...HEAD" | sort -u >"$changed_file"
  git diff --no-renames --name-only --diff-filter=D "$base...HEAD" | sort -u >"$deleted_file"
fi

# Count added + removed lines outside lockfiles and tests from unified diff.
lines=$(UNCOUNTED="$uncounted_re" awk '
  /^diff --git / {
    cur = ""
    skip = 0
    next
  }
  /^--- a\// {
    old_path = substr($0, 7)
    next
  }
  /^\+\+\+ b\// {
    cur = substr($0, 7)
    skip = (cur ~ ENVIRON["UNCOUNTED"]) ? 1 : 0
    next
  }
  /^\+\+\+ \/dev\/null$/ {
    cur = old_path
    skip = (cur ~ ENVIRON["UNCOUNTED"]) ? 1 : 0
    next
  }
  /^@@ / { next }
  !skip && cur != "" && (/^\+/ || /^-/) {
    n++
  }
  END { print n + 0 }
' "$diff_file")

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

protected_hits=$({
  grep -E "$protected_path_re" "$changed_file" || true
  grep -iE "$sensitive_path_re" "$changed_file" || true
} | sort -u)

if [ -n "$protected_hits" ]; then
  reasons+=("touches protected or security-sensitive paths:")
  while IFS= read -r p; do
    [ -n "$p" ] && reasons+=("  $p")
  done <<<"$protected_hits"
  status=1
fi

non_test_deletes=$(grep -vE "$uncounted_re" "$deleted_file" || true)
if [ -n "$non_test_deletes" ]; then
  reasons+=("deletes non-test files:")
  while IFS= read -r p; do
    [ -n "$p" ] && reasons+=("  $p")
  done <<<"$non_test_deletes"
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
