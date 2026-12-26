#!/usr/bin/env python3
"""Hermetic unit tests for executable scripts shipped inside skills."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLEET = ROOT / "plugins/kleinbem-fleet/skills"

CLASSIFY = FLEET / "steward-findings/scripts/classify-diff.sh"
CODE_METRICS = FLEET / "arch-review/scripts/code-metrics.py"
UPKEEP = FLEET / "arch-review/scripts/upkeep-scout.sh"
CHECK_DOC_PATHS = FLEET / "fleet-retro/scripts/check-doc-paths.sh"
UI_VALUES = FLEET / "web-audit/scripts/ui-values.sh"
SEO_CHECK = FLEET / "web-audit/scripts/seo-check.mjs"
VISUAL_AUDIT = FLEET / "web-audit/scripts/visual-audit.mjs"
CHECK_ARCH_NAMES = FLEET / "arch-review/scripts/check-arch-names.py"
PICK_ISSUE = FLEET / "unattended-work/scripts/pick-issue.sh"
RELEASE_SH = FLEET / "fleet-release/scripts/release.sh"


def run(
    cmd: list[str],
    *,
    cwd: Path,
    check: bool = True,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    merged_env.setdefault("GIT_AUTHOR_NAME", "Test")
    merged_env.setdefault("GIT_AUTHOR_EMAIL", "test@example.com")
    merged_env.setdefault("GIT_COMMITTER_NAME", "Test")
    merged_env.setdefault("GIT_COMMITTER_EMAIL", "test@example.com")
    if env:
        merged_env.update(env)
    return subprocess.run(
        cmd,
        cwd=cwd,
        env=merged_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=check,
    )


def init_git_repo(path: Path) -> None:
    run(["git", "init", "-b", "main"], cwd=path)
    empty_hooks = path / ".git/empty-hooks"
    empty_hooks.mkdir(exist_ok=True)
    run(["git", "config", "core.hooksPath", str(empty_hooks)], cwd=path)
    run(["git", "config", "commit.gpgsign", "false"], cwd=path)
    (path / "README.md").write_text("# demo\n", encoding="utf-8")
    run(["git", "add", "."], cwd=path)
    run(["git", "commit", "-m", "init"], cwd=path)
    run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=path)


class ClassifyDiffTests(unittest.TestCase):
    def test_small_safe_change_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "src").mkdir()
            (repo / "src/app.py").write_text("x = 1\n", encoding="utf-8")
            (repo / "tests").mkdir()
            (repo / "tests/test_app.py").write_text(
                "\n".join(f"assert {i} == {i}" for i in range(250)) + "\n",
                encoding="utf-8",
            )
            (repo / "Cargo.lock").write_text("a\n" * 300, encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "feat"], cwd=repo)

            res = run([str(CLASSIFY), "--repo", "kleinbem/demo-app"], cwd=repo, check=False)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("Gate: PASS", res.stdout)

    def test_high_blast_repo_forces_draft(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "foo.txt").write_text("hi\n", encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "minor"], cwd=repo)

            res = run([str(CLASSIFY), "--repo", "kleinbem/nix-config"], cwd=repo, check=False)
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("high-blast-radius repo", res.stdout)

    def test_high_blast_repo_from_dot_git_remote_forces_draft(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            run(["git", "remote", "add", "origin", "git@github.com:kleinbem/nix-config.git"], cwd=repo)
            (repo / "foo.txt").write_text("hi\n", encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "minor"], cwd=repo)

            res = run([str(CLASSIFY)], cwd=repo, check=False)
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("high-blast-radius repo: kleinbem/nix-config", res.stdout)

    def test_tf_and_lockfile_delete_force_draft(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "Cargo.lock").write_text("lock\n", encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "add lock"], cwd=repo)
            run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo)

            (repo / "main.tf").write_text("terraform {}\n", encoding="utf-8")
            (repo / "Cargo.lock").unlink()
            run(["git", "add", "-A"], cwd=repo)
            run(["git", "commit", "-m", "touch tf and delete lock"], cwd=repo)

            res = run([str(CLASSIFY), "--repo", "kleinbem/demo-app"], cwd=repo, check=False)
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("main.tf", res.stdout)
            self.assertIn("deletes non-test files", res.stdout)
            self.assertIn("Cargo.lock", res.stdout)

    def test_unicode_and_suppressed_diff_cannot_bypass_line_limit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "src").mkdir()
            (repo / "src/café file.py").write_text("x = 1\n" * 20, encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "unicode big"], cwd=repo)

            res = run([str(CLASSIFY), "--max-lines", "10", "--repo", "kleinbem/demo-app"], cwd=repo, check=False)
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("exceeds limit 10", res.stdout)

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / ".gitattributes").write_text("*.py -diff\n", encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "attrs"], cwd=repo)
            run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo)

            (repo / "main.py").write_text("x = 1\n" * 50, encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "suppressed"], cwd=repo)

            res = run([str(CLASSIFY), "--repo", "kleinbem/demo-app"], cwd=repo, check=False)
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("binary or diff-suppressed", res.stdout)

    def test_jj_workspace_fork_point_and_rename_gate(self) -> None:
        if not shutil.which("jj"):
            self.skipTest("jj not installed")
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            run(["jj", "git", "init", "--colocate"], cwd=repo)
            run(["jj", "config", "set", "--repo", "user.name", "Test"], cwd=repo)
            run(["jj", "config", "set", "--repo", "user.email", "test@example.com"], cwd=repo)
            run(["jj", "config", "set", "--repo", "signing.behavior", "drop"], cwd=repo)
            (repo / "app.py").write_text("a = 1\n", encoding="utf-8")
            run(["jj", "commit", "-m", "base"], cwd=repo)
            run(["jj", "bookmark", "create", "base", "-r", "@-"], cwd=repo)
            # Advance base with a protected file change; branch diverged before it.
            (repo / "AGENTS.md").write_text("# rules\n", encoding="utf-8")
            run(["jj", "commit", "-m", "main advanced"], cwd=repo)
            run(["jj", "bookmark", "set", "base", "-r", "@-"], cwd=repo)
            run(["jj", "new", "base-"], cwd=repo)
            (repo / "app.py").write_text("a = 2\n", encoding="utf-8")

            res = run([str(CLASSIFY), "--base", "base", "--repo", "kleinbem/demo"], cwd=repo, check=False)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

            # Renaming a non-test file in jj must trigger the deletion gate (parity with git --no-renames).
            (repo / "app.py").rename(repo / "app_renamed.py")
            res_rename = run([str(CLASSIFY), "--base", "base", "--repo", "kleinbem/demo"], cwd=repo, check=False)
            self.assertEqual(res_rename.returncode, 1, res_rename.stdout + res_rename.stderr)
            self.assertIn("deletes non-test files", res_rename.stdout)


class CodeMetricsTests(unittest.TestCase):
    def test_all_reports_gitignore_unicode_and_explicit_top(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / ".code-metricsignore").write_text(
                "generated*/\nvendor\nsrc/*.skip.py\n",
                encoding="utf-8",
            )
            (repo / "src/nested").mkdir(parents=True)
            (repo / "generated-v2").mkdir()
            (repo / "vendor").mkdir()
            for i in range(4):
                (repo / "src/café.py").write_text(
                    "def f():\n" + ("    if True:\n        pass\n" * (i + 1)),
                    encoding="utf-8",
                )
                (repo / "src/nested/keep.skip.py").write_text(f"val = {i}\n", encoding="utf-8")
                (repo / "src/drop.skip.py").write_text(f"drop = {i}\n", encoding="utf-8")
                (repo / "generated-v2/big.py").write_text("x = 1\n" * 50, encoding="utf-8")
                (repo / "vendor/lib.py").write_text("x = 1\n" * 50, encoding="utf-8")
                run(["git", "add", "."], cwd=repo)
                run(["git", "commit", "-m", f"rev {i}"], cwd=repo)
            # Single-file commit on src/café.py must count toward only_first in coupling.
            (repo / "src/café.py").write_text("def f():\n    return 1\n", encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "solo cafe"], cwd=repo)

            res = run([str(CODE_METRICS), "all", "--top", "20", "--json"], cwd=repo)
            data = json.loads(res.stdout)
            hotspot_paths = [r["path"] for r in data["hotspots"]]
            self.assertIn("src/café.py", hotspot_paths)
            self.assertIn("src/nested/keep.skip.py", hotspot_paths)
            self.assertNotIn("src/drop.skip.py", hotspot_paths)
            self.assertNotIn("generated-v2/big.py", hotspot_paths)
            self.assertNotIn("vendor/lib.py", hotspot_paths)
            self.assertEqual(data["coupling"][0]["first"], "src/café.py")
            self.assertEqual(data["coupling"][0]["second"], "src/nested/keep.skip.py")
            self.assertEqual(data["coupling"][0]["only_first"], 1)
            self.assertIn("src/café.py", [r["path"] for r in data["without_tests"]])


class UpkeepAndDocPathTests(unittest.TestCase):
    def test_upkeep_single_unicode_file_prints_filename(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            run(["git", "init", "-b", "main"], cwd=repo)
            empty_hooks = repo / ".git/empty-hooks"
            empty_hooks.mkdir(exist_ok=True)
            run(["git", "config", "core.hooksPath", str(empty_hooks)], cwd=repo)
            run(["git", "config", "commit.gpgsign", "false"], cwd=repo)
            (repo / "résumé.py").write_text("x = 1  # noqa: F841\n", encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "single file"], cwd=repo)

            res = run([str(UPKEEP), "--local"], cwd=repo)
            self.assertIn("résumé.py:1:x = 1  # noqa: F841", res.stdout)

    def test_outside_repo_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            outside = Path(td)
            self.assertEqual(run([str(UPKEEP), "--local"], cwd=outside, check=False).returncode, 2)
            self.assertEqual(run([str(UI_VALUES)], cwd=outside, check=False).returncode, 2)

    def test_check_doc_paths_subdir_and_globstar(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "src/lib/deep").mkdir(parents=True)
            (repo / "src/lib/deep/mod.py").write_text("print(1)\n", encoding="utf-8")
            (repo / "AGENTS.md").write_text(
                "Good: `src/lib/deep/mod.py`, `src/**/*.py`, `src/**/`, `kleinbem/skills`, `/tmp/x`, `docs/<slug>.md`.\n",
                encoding="utf-8",
            )
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "docs"], cwd=repo)

            # Works from a nested subdirectory while referencing repo-root paths.
            ok = run([str(CHECK_DOC_PATHS), "../AGENTS.md"], cwd=repo / "src", check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

            (repo / "AGENTS.md").write_text("Stale: `src/gone.py`.\n", encoding="utf-8")
            bad = run([str(CHECK_DOC_PATHS), "AGENTS.md"], cwd=repo, check=False)
            self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
            self.assertIn("stale path: src/gone.py", bad.stdout)


class WebAuditTests(unittest.TestCase):
    def test_ui_values_counts_unicode_whitespace_and_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "über.css").write_text(
                "#fade { border-radius: 8px ; width: 24px; color: #ff00aa; }\n"
                ".btn { border-radius:8px; font-size: 14px; }\n",
                encoding="utf-8",
            )
            (repo / "page.html").write_text('<a href="#cafe">go</a>\n', encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "ui"], cwd=repo)

            res = run([str(UI_VALUES)], cwd=repo)
            self.assertIn("2 8px", res.stdout)
            self.assertIn("width: 24px", res.stdout)
            self.assertIn("#ff00aa", res.stdout)
            self.assertNotIn("#cafe", res.stdout)
            self.assertNotIn("#fade", res.stdout)

    def test_seo_check_quoting_comments_and_encoded_sitemap(self) -> None:
        if not shutil.which("node"):
            self.skipTest("node not installed")
        with tempfile.TemporaryDirectory() as td:
            dist = Path(td) / "dist"
            dist.mkdir()
            (dist / "sitemap.xml").write_text(
                "<urlset><url><loc>https://example.com/?a=1&amp;b=2</loc></url></urlset>\n",
                encoding="utf-8",
            )
            (dist / "index.html").write_text(
                "<!doctype html><html lang=en><head>"
                "<!-- <meta http-equiv='refresh' content='0;url=/other'> -->"
                "<title>Home</title>"
                "<meta name='description' content='A clear description that is comfortably between fifty and one hundred sixty characters long.'>"
                "<link rel='canonical' href='https://example.com/?a=1&amp;b=2'>"
                "<meta property='og:title' content='Home'>"
                "<meta property='og:image' content='https://example.com/og.png'>"
                "</head><body><h1>Welcome</h1></body></html>\n",
                encoding="utf-8",
            )
            ok = run([str(SEO_CHECK), str(dist)], cwd=Path(td), check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

            # Commented-out description must not satisfy the check.
            (dist / "z-bad.html").write_text(
                "<html lang='en'><head><title>Home</title>"
                "<!-- <meta name='description' content='A commented description that is over fifty characters long and should be ignored.'> -->"
                "</head><body></body></html>",
                encoding="utf-8",
            )
            bad = run([str(SEO_CHECK), str(dist)], cwd=Path(td), check=False)
            self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
            self.assertIn("same title as index.html", bad.stdout)
            self.assertIn("description is 0 characters", bad.stdout)

    def test_visual_audit_self_test_and_cli_validation(self) -> None:
        if not shutil.which("node"):
            self.skipTest("node not installed")
        with tempfile.TemporaryDirectory() as td:
            ok = run([str(VISUAL_AUDIT), "--self-test"], cwd=Path(td), check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            self.assertIn("visual-audit self-test: OK", ok.stdout)

            bad = run([str(VISUAL_AUDIT), "--themes", "sepia"], cwd=Path(td), check=False)
            self.assertEqual(bad.returncode, 2)


class ArchNamesTests(unittest.TestCase):
    def test_paths_symbols_ignores_and_mermaid_checks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "src").mkdir()
            (repo / "src/worker.rs").write_text(
                "pub struct WorkerCoordinator;\npub fn start_worker() {}\n",
                encoding="utf-8",
            )
            (repo / "docs").mkdir()
            (repo / "docs/architecture.md").write_text(
                "# Arch\n\n"
                "```mermaid\n"
                'flowchart LR\n  A["Worker (isolated)"] --> B["Server"]\n'
                "```\n\n"
                "Uses `WorkerCoordinator`, `start_worker()`, `src/worker.rs`, and `IgnoredType`.\n",
                encoding="utf-8",
            )
            (repo / ".arch-namesignore").write_text("IgnoredType\n", encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "arch"], cwd=repo)

            ok = run([str(CHECK_ARCH_NAMES), "docs/architecture.md"], cwd=repo, check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

            (repo / "docs/architecture.md").write_text(
                "# Arch\n\n"
                "```mermaid\n"
                "flowchart LR\n  A[Unquoted (bad)] --> B[Line<br>break]\n"
                "```\n\n"
                "Stale `src/gone.rs` and `MissingCoordinator`.\n",
                encoding="utf-8",
            )
            bad = run([str(CHECK_ARCH_NAMES), "docs/architecture.md"], cwd=repo, check=False)
            self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
            self.assertIn("missing path `src/gone.rs`", bad.stdout)
            self.assertIn("missing symbol `MissingCoordinator`", bad.stdout)
            self.assertIn("unquoted parentheses", bad.stdout)
            self.assertIn("HTML tag", bad.stdout)

            # Relative path escaping repo root must fail with exit 2.
            esc = run([str(CHECK_ARCH_NAMES), "../outside.md"], cwd=repo, check=False)
            self.assertEqual(esc.returncode, 2)


class PickIssueAndReleaseTests(unittest.TestCase):
    def test_pick_issue_filters_collaborators_labels_and_taken_prs(self) -> None:
        if not shutil.which("jq"):
            self.skipTest("jq not installed")
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            bin_dir = base / "bin"
            bin_dir.mkdir()
            fake_gh = bin_dir / "gh"
            fake_gh.write_text(
                """#!/usr/bin/env bash
set -euo pipefail
case "$1" in
  search)
    echo '[]'
    ;;
  pr)
    echo '[{"closingIssuesReferences":[{"number":2}],"title":"wip","body":"Fixes #3"}]'
    ;;
  api)
    cat <<'JSON'
[
  {"number":1,"title":"Good issue","author_association":"OWNER","assignees":[],"labels":[{"name":"housekeeping"}],"html_url":"https://github.com/o/r/issues/1"},
  {"number":2,"title":"Linked PR","author_association":"OWNER","assignees":[],"labels":[],"html_url":"https://github.com/o/r/issues/2"},
  {"number":3,"title":"Keyword PR","author_association":"MEMBER","assignees":[],"labels":[],"html_url":"https://github.com/o/r/issues/3"},
  {"number":4,"title":"External user","author_association":"NONE","assignees":[],"labels":[],"html_url":"https://github.com/o/r/issues/4"},
  {"number":5,"title":"Assigned","author_association":"OWNER","assignees":[{"login":"m"}],"labels":[],"html_url":"https://github.com/o/r/issues/5"},
  {"number":6,"title":"Too big","author_association":"OWNER","assignees":[],"labels":[{"name":"too-big"}],"html_url":"https://github.com/o/r/issues/6"},
  {"number":7,"title":"Is a PR","author_association":"OWNER","assignees":[],"labels":[],"pull_request":{},"html_url":"https://github.com/o/r/pull/7"},
  {"number":8,"title":"Automerge task","author_association":"COLLABORATOR","assignees":[],"labels":[{"name":"automerge"}],"html_url":"https://github.com/o/r/issues/8"}
]
JSON
    ;;
esac
""",
                encoding="utf-8",
            )
            fake_gh.chmod(0o755)
            env = {"PATH": f"{bin_dir}:{os.environ['PATH']}"}
            res = run(
                [str(PICK_ISSUE), "--repo", "kleinbem/demo", "--json"],
                cwd=base,
                env=env,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            payload = json.loads(res.stdout)
            self.assertFalse(payload["queue_full"])
            self.assertEqual([i["number"] for i in payload["issues"]], [1, 8])
            self.assertTrue(payload["issues"][1]["automerge"])

            filtered = run(
                [str(PICK_ISSUE), "--repo", "kleinbem/demo", "--label", "housekeeping", "--json"],
                cwd=base,
                env=env,
                check=False,
            )
            self.assertEqual(filtered.returncode, 0, filtered.stdout + filtered.stderr)
            self.assertEqual([i["number"] for i in json.loads(filtered.stdout)["issues"]], [1])

    def test_release_validation_and_unsigned_tag_flow(self) -> None:
        if not shutil.which("jq"):
            self.skipTest("jq not installed")
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            origin = base / "origin.git"
            repo = base / "repo"
            bin_dir = base / "bin"
            bin_dir.mkdir()
            fake_gh = bin_dir / "gh"
            fake_gh.write_text(
                """#!/usr/bin/env bash
set -euo pipefail
case "$1" in
  run)
    if [ "$2" = "list" ]; then echo ""; else exit 0; fi
    ;;
  pr)
    echo '[]'
    ;;
  release)
    exit 1
    ;;
  auth)
    exit 0
    ;;
esac
""",
                encoding="utf-8",
            )
            fake_gh.chmod(0o755)

            run(["git", "init", "--bare", "-b", "main", str(origin)], cwd=base)
            repo.mkdir()
            init_git_repo(repo)
            run(["git", "remote", "add", "origin", str(origin)], cwd=repo)
            (repo / "CHANGELOG.md").write_text(
                "# Changelog\n\n## 1.2.0 — 2026-12-26\n\n- **Feature:** demo\n",
                encoding="utf-8",
            )
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "changelog"], cwd=repo)
            run(["git", "push", "-u", "origin", "main"], cwd=repo)

            env = {
                "PATH": f"{bin_dir}:{os.environ['PATH']}",
                "RELEASE_WAIT": "0",
                "RELEASE_UNSIGNED": "1",
            }
            bad_ver = run(
                [str(RELEASE_SH), "tag", "v1.2.0", "--repo", "kleinbem/demo"],
                cwd=repo,
                env=env,
                check=False,
            )
            self.assertEqual(bad_ver.returncode, 2)

            bad_major = run(
                [str(RELEASE_SH), "tag", "1.2.0", "--major-tag", "v2", "--repo", "kleinbem/demo"],
                cwd=repo,
                env=env,
                check=False,
            )
            self.assertEqual(bad_major.returncode, 2)

            ok = run(
                [str(RELEASE_SH), "tag", "1.2.0", "--major-tag", "v1", "--repo", "kleinbem/demo"],
                cwd=repo,
                env=env,
                check=False,
            )
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            tags = run(["git", "tag", "-l"], cwd=origin).stdout.splitlines()
            self.assertIn("v1.2.0", tags)
            self.assertIn("v1", tags)

            undo = run(
                [str(RELEASE_SH), "undo", "1.2.0", "--repo", "kleinbem/demo"],
                cwd=repo,
                env=env,
                check=False,
            )
            self.assertEqual(undo.returncode, 0, undo.stdout + undo.stderr)
            tags_after = run(["git", "tag", "-l"], cwd=origin).stdout.splitlines()
            self.assertNotIn("v1.2.0", tags_after)


if __name__ == "__main__":
    unittest.main(verbosity=2)
