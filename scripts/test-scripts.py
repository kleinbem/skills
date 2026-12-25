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
            (repo / "tests/test_app.py").write_text("\n".join(f"assert {i} == {i}" for i in range(250)) + "\n", encoding="utf-8")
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

    def test_protected_path_and_delete_force_draft(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "src/auth").mkdir(parents=True)
            (repo / "src/auth/token.py").write_text("ok = True\n", encoding="utf-8")
            (repo / "README.md").unlink()
            run(["git", "add", "-A"], cwd=repo)
            run(["git", "commit", "-m", "touch auth and delete readme"], cwd=repo)

            res = run([str(CLASSIFY), "--repo", "kleinbem/demo-app"], cwd=repo, check=False)
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("protected or security-sensitive", res.stdout)
            self.assertIn("deletes non-test files", res.stdout)

    def test_over_line_limit_forces_draft(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "big.py").write_text("x = 1\n" * 20, encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "big"], cwd=repo)

            res = run([str(CLASSIFY), "--max-lines", "10", "--repo", "kleinbem/demo-app"], cwd=repo, check=False)
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("exceeds limit 10", res.stdout)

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

    def test_jj_workspace_uses_fork_point(self) -> None:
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


class CodeMetricsTests(unittest.TestCase):
    def test_all_reports_and_ignore(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / ".code-metricsignore").write_text("/generated/\n", encoding="utf-8")
            (repo / "src").mkdir()
            (repo / "generated").mkdir()
            for i in range(4):
                (repo / "src/a.py").write_text(
                    "def f():\n" + ("    if True:\n        pass\n" * (i + 1)),
                    encoding="utf-8",
                )
                (repo / "src/b.py").write_text(f"val = {i}\n", encoding="utf-8")
                (repo / "generated/big.py").write_text("x = 1\n" * 50, encoding="utf-8")
                run(["git", "add", "."], cwd=repo)
                run(["git", "commit", "-m", f"rev {i}"], cwd=repo)
            # Single-file commit on src/a.py must count toward only_first in coupling.
            (repo / "src/a.py").write_text("def f():\n    return 1\n", encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "solo a"], cwd=repo)

            res = run([str(CODE_METRICS), "all", "--json"], cwd=repo)
            data = json.loads(res.stdout)
            hotspot_paths = [r["path"] for r in data["hotspots"]]
            self.assertIn("src/a.py", hotspot_paths)
            self.assertNotIn("generated/big.py", hotspot_paths)
            self.assertEqual(data["coupling"][0]["first"], "src/a.py")
            self.assertEqual(data["coupling"][0]["second"], "src/b.py")
            self.assertEqual(data["coupling"][0]["only_first"], 1)
            self.assertEqual(data["indentation"][0]["path"], "src/a.py")
            self.assertIn("src/a.py", [r["path"] for r in data["without_tests"]])


class UpkeepAndDocPathTests(unittest.TestCase):
    def test_upkeep_finds_suppressions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "mod.py").write_text("x = 1  # noqa: F841\n", encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "add suppression"], cwd=repo)

            res = run([str(UPKEEP), "--local"], cwd=repo)
            self.assertIn("mod.py:1:x = 1  # noqa: F841", res.stdout)

    def test_outside_repo_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            outside = Path(td)
            self.assertEqual(run([str(UPKEEP), "--local"], cwd=outside, check=False).returncode, 2)
            self.assertEqual(run([str(UI_VALUES)], cwd=outside, check=False).returncode, 2)

    def test_check_doc_paths(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "src").mkdir()
            (repo / "src/main.py").write_text("print(1)\n", encoding="utf-8")
            (repo / "AGENTS.md").write_text(
                "Good: `src/main.py`, `src/`, `src/*.py`, `kleinbem/skills`, `/tmp/x`, `docs/<slug>.md`.\n",
                encoding="utf-8",
            )
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "docs"], cwd=repo)

            ok = run([str(CHECK_DOC_PATHS), "AGENTS.md"], cwd=repo, check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

            (repo / "AGENTS.md").write_text("Stale: `src/gone.py`.\n", encoding="utf-8")
            bad = run([str(CHECK_DOC_PATHS), "AGENTS.md"], cwd=repo, check=False)
            self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
            self.assertIn("stale path: src/gone.py", bad.stdout)


class WebAuditTests(unittest.TestCase):
    def test_ui_values_counts_and_skips_anchors(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            init_git_repo(repo)
            (repo / "app.css").write_text(
                "#fade { border-radius: 8px; color: #ff00aa; }\n"
                ".btn { border-radius: 8px; font-size: 14px; }\n",
                encoding="utf-8",
            )
            (repo / "page.html").write_text('<a href="#cafe">go</a>\n', encoding="utf-8")
            run(["git", "add", "."], cwd=repo)
            run(["git", "commit", "-m", "ui"], cwd=repo)

            res = run([str(UI_VALUES)], cwd=repo)
            self.assertIn("2 8px", res.stdout)
            self.assertIn("#ff00aa", res.stdout)
            self.assertNotIn("#cafe", res.stdout)
            self.assertNotIn("#fade", res.stdout)

    def test_seo_check_valid_and_invalid(self) -> None:
        if not shutil.which("node"):
            self.skipTest("node not installed")
        with tempfile.TemporaryDirectory() as td:
            dist = Path(td) / "dist"
            dist.mkdir()
            (dist / "sitemap.xml").write_text(
                "<urlset><url><loc>https://example.com/</loc></url></urlset>\n",
                encoding="utf-8",
            )
            (dist / "index.html").write_text(
                '<!doctype html><html lang="en"><head>'
                "<title>Home</title>"
                '<meta name="description" content="A clear description that is comfortably between fifty and one hundred sixty characters long.">'
                '<link rel="canonical" href="https://example.com/">'
                '<meta property="og:title" content="Home">'
                '<meta property="og:image" content="https://example.com/og.png">'
                "</head><body><h1>Welcome</h1></body></html>\n",
                encoding="utf-8",
            )
            ok = run([str(SEO_CHECK), str(dist)], cwd=Path(td), check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

            (dist / "z-bad.html").write_text("<html><head><title>Home</title></head><body></body></html>", encoding="utf-8")
            bad = run([str(SEO_CHECK), str(dist)], cwd=Path(td), check=False)
            self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
            self.assertIn("same title as index.html", bad.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
