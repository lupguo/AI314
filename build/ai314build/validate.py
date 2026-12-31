"""内容校验：结构、命名、场景原则、栈蓝图、敏感信息、版本号（不设行数/Token 预算卡控）。"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .model import Project

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
SECRET = re.compile(
    r"(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|password\s*=\s*['\"][^'\"]+)",
    re.IGNORECASE,
)
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
STACK_SECTIONS = ("## 1.", "## 2.", "## 3.", "## 4.")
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


def _check_sections(text: str, target: Path, err) -> None:
    for sec in STACK_SECTIONS:
        if not re.search(rf"^{re.escape(sec)}", text, re.M):
            err(target, f"缺少标准章节 '{sec}'（技术栈/目录拓扑/编码红线/自检命令）")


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


def _check_stacks(project: Project, seen: dict[str, Path], err) -> None:
    if not project.stacks:
        return
    if not project.stacks_target_skill or project.stacks_target_skill not in seen:
        err(
            project.root / "ai314.toml",
            f"stacks.target_skill '{project.stacks_target_skill}' 不存在于已加载技能中",
        )
    for st in project.stacks:
        if not NAME_RE.match(st.name) or len(st.name) > 64:
            err(st.src_dir, f"栈目录名 '{st.name}' 必须是 ≤64 字符的小写 kebab-case")
        if not st.blueprint_path.is_file():
            err(st.blueprint_path, "缺少 BLUEPRINT.md")
            continue
        text = st.blueprint_path.read_text(encoding="utf-8")
        _check_sections(text, st.blueprint_path, err)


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
        if prefix == "stack-":
            _check_sections(md.read_text(encoding="utf-8"), md, err)

    _check_principles(project, err)
    _check_stacks(project, seen, err)

    scan_files: list[Path] = [
        project.rule_path,
        *(p for s in project.skills for p in s.src_dir.rglob("*") if p.is_file()),
        *(p for st in project.stacks for p in st.src_dir.rglob("*") if p.is_file()),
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
