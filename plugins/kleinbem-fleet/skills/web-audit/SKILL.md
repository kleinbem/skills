---
name: web-audit
description: >-
  Audit frontend UI consistency and built websites (CSS token drift, Lighthouse,
  pa11y, SEO/OG tags, broken links, security headers). Adapted from
  ArjanCodes/agent-baseline (MIT).
disable-model-invocation: true
---
# Web & UI audit

Run after layout, stylesheet, `<head>`, image, or font changes on frontend/web
repos (`kleinbem-site`, `attic-ui`, `foyer`, `meet-cue`), or before shipping a
site update. Bundled scripts live under `~/.agents/skills/web-audit/scripts/`
(fleet home-manager install) or this skill's `scripts/` directory (Claude Code
plugin marketplace install).

## 1. UI token & style consistency

Run from the repo root (optional path filter):
```bash
~/.agents/skills/web-audit/scripts/ui-values.sh [path...]
```
Read the bottom of each frequency list: rare font sizes, corner radii, shadows,
transition durations, spacing values, or literal hex/rgb/hsl colors usually
indicate drift from shared tokens/components.

Compare touched UI against the nearest existing component of the same kind:
- **Shared controls & tokens:** reuse existing components and theme variables
  instead of literal colors or one-off spacing/radius/timing values.
- **States & themes:** verify hover, keyboard focus, disabled, and selected
  states in both light and dark modes.
- **Waiting & errors:** avoid spinners for sub-second actions; state what could
  not be done and why on error.

## 2. Headless visual & WCAG AA contrast audit

Static CSS scans miss rendered contrast, Tailwind preflight modal centering,
heading skips, and dark/light theme regressions. Start the built app locally
(or dev/preview server) and run:
```bash
~/.agents/skills/web-audit/scripts/visual-audit.mjs \
  --url http://127.0.0.1:4173 \
  --routes /,/about \
  --themes dark,light \
  --out /tmp/visual-audit
```
- Uses Node's built-in CDP client over Chromium with an isolated temporary
  profile (zero npm dependencies).
- Checks WCAG 2.1 AA contrast ratios (4.5:1 normal, 3.0:1 large) with
  alpha-composited ancestor backgrounds, pinned `<dialog open>` modals,
  heading skips (`h2 -> h4`), missing/duplicate `<h1>`, `<title>`/`<html lang>`,
  horizontal overflow, orphaned inputs, nameless controls, and console errors.
- Pass `--json` for machine-readable output or `--out <dir>` to capture PNG
  screenshots for visual review in both themes.

## 3. Built site audit (SEO, speed, a11y, links, headers)

Build the static site and serve the build locally in the background (stop the
server when done), then run:
```bash
~/.agents/skills/web-audit/scripts/seo-check.mjs <build-dir> [skip...]
~/.agents/skills/web-audit/scripts/site-audit.sh pages <local-url> <build-dir> [skip...]
~/.agents/skills/web-audit/scripts/site-audit.sh links <local-url>
~/.agents/skills/web-audit/scripts/site-audit.sh headers <https://live-url>
```
- `seo-check.mjs` checks `<title>`, meta description (50–160 chars), canonical
  URL, `og:title`/`og:image`, single `<h1>`, `<html lang>`, sitemap alignment,
  and duplicate titles/descriptions.
- `site-audit.sh pages` runs Lighthouse (mobile + desktop; aim ≥90 perf/BP,
  100 a11y/SEO) and pa11y (axe + HTMLCS; set `PA11Y_WAIT` ms if animations take
  longer than 1s).
- `headers` requires the live `https://` URL (verifies HSTS, `nosniff`,
  referrer/permissions policies, framing protection, and `http://` → `https://`
  redirect).

## 4. Quick manual checks

Automated tools catch roughly a third of UX/a11y regressions. Spot-check:
- **Keyboard only:** reachable focus order, visible focus rings, Escape closes
  dialogs/menus.
- **Zoom & narrow viewport:** 200% zoom and 320px width with no clipping or
  horizontal scroll.
- **Dark mode & reduced motion:** contrast holds and nothing disappears.
- **Canonical addresses:** non-canonical hosts redirect cleanly to the single
  `https://` canonical origin.
