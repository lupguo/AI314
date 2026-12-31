"""Antigravity 适配器：rule → rules/AGENTS.md；全部 skill（含 principle-*）→ skills/（零 hooks）。"""
from __future__ import annotations

import json
from pathlib import Path

from packaging.builder import append_principles_index, copy_skills


def write(project, rule_text: str, out_dir: Path) -> None:
    manifest = out_dir / ".antigravity-plugin/plugin.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({
        "name": project.name,
        "displayName": "AI314",
        "version": project.version,
        "description": project.description,
        "author": {"name": project.author},
        "repository": project.repository,
        "license": "MIT",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "rules").mkdir()
    principles_hint = f"$HOME/.gemini/config/plugins/{project.name}/skills"
    rendered_rule = append_principles_index(rule_text, project, principles_hint)
    (out_dir / "rules/AGENTS.md").write_text(rendered_rule, encoding="utf-8")
    copy_skills(project, out_dir / "skills", inject_disable_model_invocation=False)
