#!/usr/bin/env python3
"""Structural checks for the skills marketplace (run by CI and `just check`).

- every SKILL.md has YAML frontmatter with `name` (= its directory) and a
  `description`
- a model-invoked skill's description fits in DESCRIPTION_MAX characters:
  it is listed in every agent turn, the SKILL.md body only loads on use
- organization and repository skills (`*-org`, `*-contributing`, except the
  always-loaded `upstream-contributing`) are manual:
  `disable-model-invocation: true`
- every plugin directory is listed in .claude-plugin/marketplace.json and
  every listed source exists
- every skill has a row in the README table
- skills named in backticks as `<x>-org` / `<x>-contributing` exist,
  `~/.agents/skills/<skill>/<path>` references (including nested scripts and
  references) point at a file in this repo, and relative Markdown links inside
  skills resolve
- every script under `plugins/*/skills/*/scripts/` is executable and passes
  syntax verification (`bash -n`, `py_compile`, or `node --check`)
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

DESCRIPTION_MAX = 300

root = Path(__file__).resolve().parent.parent
errors: list[str] = []


def err(path: Path, msg: str) -> None:
    errors.append(f"{path.relative_to(root)}: {msg}")


def _detect_script_kind(script: Path) -> str | None:
    suffix = script.suffix.lower()
    if suffix == ".sh":
        return "bash"
    if suffix == ".py":
        return "python"
    if suffix in {".mjs", ".js"}:
        return "node"
    try:
        first_line = script.read_text(encoding="utf-8", errors="replace").splitlines()[:1]
    except OSError:
        return None
    if not first_line or not first_line[0].startswith("#!"):
        return None
    shebang = first_line[0]
    if "bash" in shebang:
        return "bash"
    if re.search(r"\bsh\b", shebang):
        return "sh"
    if "python" in shebang:
        return "python"
    if "node" in shebang:
        return "node"
    return None


def check_script(script: Path) -> None:
    if not os.access(script, os.X_OK):
        err(script, "script under scripts/ is not executable (+x)")
    kind = _detect_script_kind(script)
    if kind in {"bash", "sh"}:
        shell = "bash" if kind == "bash" else "sh"
        proc = subprocess.run(
            [shell, "-n", str(script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if proc.returncode != 0:
            err(script, f"{shell} -n failed: {proc.stderr.strip()}")
    elif kind == "python":
        try:
            compile(script.read_text(encoding="utf-8"), str(script), "exec")
        except SyntaxError as exc:
            err(script, f"python syntax error: {exc.msg} (line {exc.lineno})")
    elif kind == "node" and shutil.which("node"):
        proc = subprocess.run(
            ["node", "--check", str(script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if proc.returncode != 0:
            err(script, f"node --check failed: {proc.stderr.strip()}")


skills: dict[str, Path] = {}
for md in sorted(root.glob("plugins/*/skills/*/SKILL.md")):
    text = md.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    if not m:
        err(md, "no YAML frontmatter")
        continue
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as exc:
        err(md, f"invalid frontmatter: {exc}")
        continue
    name = fm.get("name")
    if name != md.parent.name:
        err(md, f"name {name!r} does not match directory {md.parent.name!r}")
    if not str(fm.get("description", "")).strip():
        err(md, "missing description")
    manual = bool(name and re.search(r"-(org|contributing)$", name) and name != "upstream-contributing")
    if manual and fm.get("disable-model-invocation") is not True:
        err(md, "organization/repository skill needs disable-model-invocation: true")
    desc_len = len(" ".join(str(fm.get("description", "")).split()))
    if fm.get("disable-model-invocation") is not True and desc_len > DESCRIPTION_MAX:
        err(md, f"description is {desc_len} characters, max {DESCRIPTION_MAX}: move detail into the body")
    if name:
        skills[name] = md.parent

market = json.loads((root / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
listed = {Path(p["source"]).name for p in market["plugins"]}
for p in market["plugins"]:
    if not (root / p["source"] / ".claude-plugin/plugin.json").is_file():
        err(root / ".claude-plugin/marketplace.json", f"{p['name']}: no plugin.json under {p['source']}")
for d in sorted((root / "plugins").iterdir()):
    if d.is_dir() and d.name not in listed:
        err(d, "plugin not listed in .claude-plugin/marketplace.json")

readme = (root / "README.md").read_text(encoding="utf-8")
for name, d in skills.items():
    if not re.search(rf"^\|[^|]*\|\s*`{re.escape(name)}`\s*\|", readme, re.MULTILINE):
        err(d / "SKILL.md", "no row in the README table")

for skill_dir in sorted(skills.values()):
    for md in sorted(skill_dir.rglob("*.md")):
        text = md.read_text(encoding="utf-8")
        for ref in sorted(set(re.findall(r"`([a-z0-9-]+-(?:org|contributing))`", text))):
            if ref not in skills:
                err(md, f"names skill `{ref}`, which does not exist")
        for skill, rel in sorted(
            set(re.findall(r"~/\.agents/skills/([a-z0-9-]+)/([A-Za-z0-9_./-]+)", text))
        ):
            clean_rel = rel.rstrip(".,;:)")
            target_path = skills[skill] / clean_rel if skill in skills else None
            ok = (
                target_path is not None
                and (target_path.is_dir() if clean_rel.endswith("/") else target_path.is_file())
            )
            if not ok:
                err(md, f"~/.agents/skills/{skill}/{clean_rel} does not exist in this repo")
        # Verify relative Markdown links outside code blocks/inline code resolve to real files.
        prose = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
        prose = re.sub(r"`[^`\n]+`", "", prose)
        for target in sorted(set(re.findall(r"(?<!!)\[[^\]]+\]\(([^)\s]+)\)", prose))):
            if target.startswith(("http://", "https://", "mailto:", "#", "<", "/")):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part or "<" in path_part or ">" in path_part or path_part == "...":
                continue
            if not (md.parent / path_part).exists():
                err(md, f"relative link target {target!r} does not exist")

    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for script in sorted(scripts_dir.iterdir()):
            if script.is_file():
                check_script(script)

for e in errors:
    print(f"::error::{e}" if "GITHUB_ACTIONS" in os.environ else e)
print(f"{len(skills)} skills, {len(errors)} problems")
sys.exit(1 if errors else 0)
