---
name: brand-sync
description: >-
  Coordinate Martin Kleinberger's public brand, 2026 CV, website/blog, and
  cross-platform profiles from the kleinbem-site SSOT. Load when updating bio,
  roles, projects, blog posts, CVs, GitHub/HF/DEV.to profiles, or running a
  periodic brand drift audit.
---

Coordinate public profiles, CVs, and blog syndication from the single source of truth in `kleinbem/kleinbem-site`.

## Source of truth and boundaries

- **Canonical SSOT:** `kleinbem-site/src/lib/data/{site,links,experience,services}.ts` and `kleinbem-site/src/lib/blog/posts/*.md`.
- **Evergreen copy:** Use `Principal Systems & AI Infrastructure Engineer` and `Mesh-LLM and Nixpkgs maintainer`. Keep bios, READMEs, `experience.ts`, and CVs free of daily-drifting PR, run, or star counts.
- **Privacy boundary:** Personal phone, street address, and private referee contacts stay strictly in `~/.config/kleinbem/private_contact.json` (`0600`) and local/Google Drive CV exports — never commit them to any repo or public profile.
- **LinkedIn / Indeed guardrail:** Never run headless browser automation or unofficial bots against LinkedIn or Indeed (account-restriction risk). Generate clean paste-ready copy or run the local clipboard wizard for Martin to paste manually.

## Sync procedure

Execute only the branches that match the requested update, then verify every touched target before finishing:

1. **Update SSOT first (`kleinbem-site`)** in a dedicated `just jj::ws-new kleinbem-site <name>` workspace:
   - Edit `site.ts`, `links.ts`, `experience.ts`, `services.ts`, or add a post under `src/lib/blog/posts/<slug>.md`.
   - Verify with `npm run test:scripts && npm run check && npm run build`.
   - After layout, stylesheet, `<head>`, or metadata edits, run the built-site and CSS token checks from `/web-audit` (`~/.agents/skills/web-audit/SKILL.md` or `../web-audit/SKILL.md` inside the plugin).
   - Open a PR (`--label cr-review` when touching `.github/`), resolve review threads, and merge.
2. **Rebuild and sync local CVs** once `experience.ts` or `site.ts` changes:
   - Run `npm run build:cv -- --sync-gdrive` inside `kleinbem-site` (overlays `~/.config/kleinbem/private_contact.json` and writes 2-page PDFs + ATS DOCX/TXT to Google Drive).
   - Visually inspect `dist/cv/Martin_Kleinberger_CV_2026_Photo.pdf` to confirm exact 2-page pagination.
3. **Sync API-backed profiles and audit drift:**
   - Run `npm run sync:profiles` (dry-run) or `npm run sync:profiles -- --apply` (adds `--syndicate-devto` when `DEVTO_API_KEY` is configured).
   - `sync-profiles.yaml` also runs automatically on SSOT/blog pushes to `main` and Mondays 08:00 UTC, alerting `ntfy.kleinbem.dev` on drift or error.
   - Check that every new public repo has `homepage_url = "https://www.kleinbem.dev"` in `kleinbem/github-config` OpenTofu.
4. **Keep GitHub READMEs aligned:**
   - `kleinbem/kleinbem` auto-syncs its `Latest Writing` section from `https://www.kleinbem.dev/rss.xml` via `sync-blog-posts.yaml`.
   - Update project bullets in `kleinbem/README.md` and `kleinbem-dev/.github/profile/README.md` when flagship repos launch or change role.
5. **Coordinate manual & social channels (AI drafting):**
   - For a new `/blog/<slug>` post: draft concise launch copy tailored to X (thread), LinkedIn (feed post), and Substack (syndication intro pointing back to the canonical `kleinbem.dev/blog/<slug>` URL). Present drafts for approval before posting.
   - For one-time evergreen signposts (DEV.to bio, NixOS Discourse visibility, YouTube, Substack, X, `g.dev`, HF bio, Docker Hub, Gravatar): only touch when `sync_profiles.py` reports `MANUAL` drift or Martin adds a new platform; keep them evergreen so they rarely need edits.
   - For LinkedIn / Indeed career updates (~1–2×/year): regenerate clean copy aligned 100% with `experience.ts` and the latest ATS `.docx` in Google Drive.

## Completion criterion

Every changed SSOT file is built and merged, local/Drive CVs match the SSOT on 2 pages with zero PII committed to Git, `sync_profiles.py` reports zero unexpected drift or errors, and any manual/social copy is delivered ready to approve or paste.
