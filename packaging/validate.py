"""结构、命名、frontmatter 与密钥扫描校验。"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .model import Project

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
SECRET = re.compile(
    r"(sk-[A-Za-z0-9]{20,}"
    r"|ghp_[A-Za-z0-9]{20,}"
    r"|github_pat_[A-Za-z0-9_]{20,}"
    r"|AKIA[0-9A-Z]{16}"
    r"|xox[baprs]-[A-Za-z0-9-]{10,}"
    r"|AIza[0-9A-Za-z_-]{35}"
    r"|-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"
    r"|password\s*=\s*['\"][^'\"]+)",
    re.IGNORECASE,
)
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
TEXT_SUFFIXES = {".md", ".tpl", ".html", ".sh", ".txt", ".toml", ".json", ".yaml", ".yml", ".py", ".js", ""}


@dataclass(frozen=True)
class Issue:
    level: str  # "error" | "warn"
    path: str
    msg: str


def _rel(project: Project, p: Path) -> str:
    try:
        return str(p.relative_to(project.root))
    except ValueError:
        return str(p)


def _check_principles(project: Project, err) -> None:
    seen: dict[str, Path] = {}
    for p in project.principles:
        if not p.scenario:
            err(p.src_path, "frontmatter 缺少 scenario")
            continue
        if p.scenario != p.file_stem:
            err(p.src_path, f"scenario '{p.scenario}' 与文件名 '{p.file_stem}' 不一致")
        if not NAME_RE.match(p.scenario) or len(p.scenario) > 64:
            err(p.src_path, f"scenario '{p.scenario}' 必须是 ≤64 字符的小写 kebab-case")
        if len(p.triggers) < 6:
            err(p.src_path, "triggers 缺失或过短（<6 字），影响索引触发")
        if p.scenario in seen:
            err(p.src_path, f"场景名 '{p.scenario}' 与 {_rel(project, seen[p.scenario])} 重复")
        seen[p.scenario] = p.src_path


def validate(project: Project) -> list[Issue]:
    issues: list[Issue] = []

    def err(p: Path, msg: str) -> None:
        issues.append(Issue("error", _rel(project, p), msg))

    if not SEMVER.match(project.version):
        err(project.root / "ai314.toml", f"version '{project.version}' 不是 semver (x.y.z)")
    if not project.rule_path.is_file():
        err(project.rule_path, "宪法源文件不存在")

    prefixes = {l.id: l.prefix for l in project.layers}
    seen: dict[str, Path] = {}
    for s in project.skills:
        md = s.src_dir / "SKILL.md"
        if not s.name:
            err(md, "frontmatter 缺少 name")
            continue
        if s.name != s.dir_name:
            err(md, f"name '{s.name}' 与目录名 '{s.dir_name}' 不一致")
        if not NAME_RE.match(s.name) or len(s.name) > 64:
            err(md, f"name '{s.name}' 必须是 ≤64 字符的小写 kebab-case")
        prefix = prefixes.get(s.layer_id, "")
        if prefix and not s.name.startswith(prefix):
            err(md, f"{s.layer_id} 层技能名必须以 '{prefix}' 开头")
        if len(s.description) < 10:
            err(md, "description 缺失或过短（<10 字），影响技能触发")
        if s.name in seen:
            err(md, f"技能名 '{s.name}' 与 {_rel(project, seen[s.name])} 重复")
        seen[s.name] = md

    _check_principles(project, err)

    scan_files: list[Path] = [
        project.rule_path,
        *(p for s in project.skills for p in s.src_dir.rglob("*") if p.is_file()),
    ]
    if project.principles_dir and project.principles_dir.is_dir():
        scan_files.extend(p for p in project.principles_dir.rglob("*") if p.is_file())
    else:
        scan_files.extend(p.src_path for p in project.principles)

    for f in scan_files:
        if f.is_file() and f.suffix in TEXT_SUFFIXES:
            if SECRET.search(f.read_text(encoding="utf-8", errors="ignore")):
                err(f, "检测到疑似硬编码密钥或凭证")
    return issues
