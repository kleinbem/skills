#!/usr/bin/env bash
# Run built-website audits and report only failures/warnings (adapted from
# ArjanCodes/agent-baseline audit.sh, MIT).
#
# Usage:
#   site-audit.sh pages <local-url> <build-dir> [skip...]
#   site-audit.sh links <local-url>
#   site-audit.sh headers <https://live-url>
set -euo pipefail

if [ "$#" -lt 1 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then
  sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi

need() {
  local tool=$1
  command -v "$tool" >/dev/null 2>&1 || {
    echo "Missing required tool: $tool" >&2
    exit 2
  }
}

command_name=$1
url=${2:-}
url=${url%/}
[ -n "$url" ] || { echo "usage: site-audit.sh pages|links|headers <url> ..." >&2; exit 2; }
status=0

case "$command_name" in
pages)
  need jq
  need npx
  [ "$#" -ge 3 ] || { echo "usage: site-audit.sh pages <url> <build-dir> [skip...]" >&2; exit 2; }
  build=$3
  shift 3
  [ -d "$build" ] || { echo "No build in $build: build the site first." >&2; exit 2; }
  wait_ms=${PA11Y_WAIT:-1000}
  case "$wait_ms" in
    ''|*[!0-9]*) echo "PA11Y_WAIT is not a number of milliseconds: $wait_ms" >&2; exit 2 ;;
  esac
  out=$(mktemp -d)
  chrome=${PUPPETEER_EXECUTABLE_PATH:-}
  if [ -z "$chrome" ]; then
    chrome=$(command -v google-chrome chromium chromium-browser 2>/dev/null | head -n 1 || true)
  fi
  if [ -n "$chrome" ]; then
    export PUPPETEER_EXECUTABLE_PATH="$chrome" CHROME_PATH="$chrome"
  fi
  list=$out/pages
  (cd "$build" && find . -name '*.html' | sed 's|^\./||' | sort) >"$list"
  for skip in "$@"; do
    SKIP=$skip awk 'index($0, ENVIRON["SKIP"]) != 1' "$list" >"$list.new"
    mv "$list.new" "$list"
  done
  printf '%-40s %-8s %5s %5s %5s %5s\n' page device perf a11y bp seo
  while IFS= read -r page; do
    grep -qiE 'http-equiv=["'"'"']?refresh' "$build/$page" && continue
    seo=true
    if [ "$page" = "404.html" ] ||
      (grep -oiE '<meta[^>]*>' "$build/$page" || true) | grep -i robots | grep -qi noindex; then
      seo=false
    fi
    path=/$(printf '%s' "$page" | sed -E 's|(^|/)index\.html$|\1|')
    for device in mobile desktop; do
      preset=()
      [ "$device" = desktop ] && preset=(--preset=desktop)
      # Preserve relative directory structure so a/b.html and a_b.html never collide.
      report="$out/reports/${page%.html}-$device.json"
      mkdir -p "$(dirname "$report")"
      if ! npx -y lighthouse@12 "$url$path" --quiet --chrome-flags="--headless=new" "${preset[@]}" \
        --output=json --output-path="$report" >/dev/null 2>&1 </dev/null; then
        echo "$path: Lighthouse failed ($device)"
        status=1
        continue
      fi
      line=$(jq -r '.categories | [.performance, .accessibility, ."best-practices", .seo]
        | if any(. == null or .score == null) then empty else map(.score * 100 | round) | @tsv end' "$report" 2>/dev/null || true)
      read -r -a scores <<<"$line"
      if [ "${#scores[@]}" -ne 4 ]; then
        echo "$path: Lighthouse report missing category scores ($device)"
        status=1
        continue
      fi
      printf '%-40s %-8s %5s %5s %5s %5s\n' "$path" "$device" "${scores[0]}" "${scores[1]}" "${scores[2]}" "${scores[3]}"
      [ "$seo" = true ] || [ "${scores[3]}" -ge 100 ] || echo "    SEO not counted: a 404 or noindex page"
      if [ "${scores[0]}" -lt 90 ] || [ "${scores[1]}" -lt 100 ] || [ "${scores[2]}" -lt 90 ] || { [ "$seo" = true ] && [ "${scores[3]}" -lt 100 ]; }; then
        echo "    warning: below aim (90 perf/BP, 100 a11y/SEO):"
        jq -r --argjson seo "$seo" '. as $report | .categories | to_entries[]
          | select($seo or .key != "seo") | .value.auditRefs[].id as $id | $report.audits[$id] // empty
          | select(.score != null and .score < 0.9 and .scoreDisplayMode != "informative")
          | "    \(.id): \(.title)"' "$report" | sort -u
      fi
    done
    if ! npx -y pa11y@9 --runner axe --runner htmlcs --wait "$wait_ms" --reporter json \
      "$url$path" >"$out/pa11y.json" 2>"$out/pa11y.log" </dev/null &&
      ! jq -e 'type == "array"' "$out/pa11y.json" >/dev/null 2>&1; then
      echo "$path: pa11y could not run: $(tail -n 1 "$out/pa11y.log")"
      status=1
      continue
    fi
    found=$(jq -r '.[] | select(.runnerExtras.needsFurtherReview | not)
      | "    \(.runner) \(.code) \(.selector)"' "$out/pa11y.json")
    if [ -n "$found" ]; then
      echo "$path: accessibility"
      echo "$found"
      status=1
    fi
  done <"$list"
  echo "Lighthouse reports: $out/reports"
  ;;
links)
  need npx
  npx -y linkinator@6 "$url/" --recurse --skip "^(?!${url})" || status=1
  npx -y linkinator@6 "$url/" --recurse || status=1
  ;;
headers)
  need curl
  case "$url" in
    https://*) ;;
    *) echo "headers needs the live https:// url, not: $url" >&2; exit 2 ;;
  esac
  if ! raw_headers=$(curl -sSIL "$url/" 2>&1); then
    echo "failed to fetch $url/: $raw_headers"
    exit 1
  fi
  headers=$(printf '%s\n' "$raw_headers" | tr -d '\r' | awk '/^HTTP\//{block=""} {block=block $0 "\n"} END{printf "%s", block}')
  # Require an active HSTS policy with positive max-age (> 0).
  hsts_line=$(printf '%s\n' "$headers" | grep -iE '^strict-transport-security:' | head -n 1 || true)
  hsts_age=$(printf '%s\n' "$hsts_line" | grep -oiE 'max-age=[0-9]+' | head -n 1 | cut -d= -f2 || true)
  if [ -z "$hsts_age" ] || [ "$hsts_age" -le 0 ]; then
    echo "missing or inactive: strict-transport-security (positive max-age required)"
    status=1
  fi
  for header in 'x-content-type-options: *nosniff' referrer-policy \
    permissions-policy x-frame-options 'content-security-policy:.*frame-ancestors'; do
    printf '%s\n' "$headers" | grep -qiE "^$header" || {
      echo "missing: $header"
      status=1
    }
  done
  host=${url#https://}
  if final=$(curl -sSIL -o /dev/null -w '%{url_effective}' "http://$host/" 2>&1); then
    [ "${final%/}" = "$url" ] || { echo "http://$host/ ends at $final, not $url"; status=1; }
  else
    echo "http://$host/ unreachable: $final"
    status=1
  fi
  ;;
*)
  echo "usage: site-audit.sh pages|links|headers <url> ..." >&2
  exit 2
  ;;
esac

exit "$status"
