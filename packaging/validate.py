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
IGNORED_TOP_NAMES = {".DS_Store", "__pycache__"}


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


def _check_layers(project: Project, err) -> None:
    skills_by_layer: dict[str, set[str]] = {}
    for s in project.skills:
        skills_by_layer.setdefault(s.layer_id, set()).add(s.name or s.dir_name)

    toml_path = project.root / "ai314.toml"
    for layer in project.layers:
        if layer.manual_only_error:
            err(toml_path, f"层 '{layer.id}' 配置无效：{layer.manual_only_error}")
        if not layer.skills_dir.is_dir():
            err(layer.skills_dir, f"层 '{layer.id}' 的目录不存在")
            continue
        for entry in sorted(layer.skills_dir.iterdir()):
            if entry.name in IGNORED_TOP_NAMES:
                continue
            if entry.is_file() and entry.name.lower() == "readme.md":
                continue
            if entry.name.startswith("."):
                err(entry, f"层 '{layer.id}' 不允许隐藏条目 '{entry.name}'")
                continue
            if entry.is_file() or not entry.is_dir():
                err(entry, f"层 '{layer.id}' 不允许顶层散落文件，请改为 '<name>/SKILL.md' 独立目录")
                continue
            if not (entry / "SKILL.md").is_file():
                err(entry, f"层 '{layer.id}' 子目录缺少 SKILL.md")
        if isinstance(layer.manual_only, tuple):
            known = skills_by_layer.get(layer.id, set())
            for name in layer.manual_only:
                if name not in known:
                    err(toml_path, f"层 '{layer.id}' 的 manual_only 引用了不存在的技能 '{name}'")


def validate(project: Project) -> list[Issue]:
    issues: list[Issue] = []

    def err(p: Path, msg: str) -> None:
        issues.append(Issue("error", _rel(project, p), msg))

    if not SEMVER.match(project.version):
        err(project.root / "ai314.toml", f"version '{project.version}' 不是 semver (x.y.z)")
    if not project.rule_path.is_file():
        err(project.rule_path, "宪法源文件不存在")

    _check_layers(project, err)

    prefixes = {l.id: l.prefix for l in project.layers}
    seen: dict[str, Path] = {}
    for s in project.skills:
        md = s.src_dir / "SKILL.md"
        if s.has_disable_model_invocation:
            err(md, "源码 SKILL.md 禁止手写 disable-model-invocation（应由平台适配器按 manual_only 注入）")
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

    scan_files: list[Path] = [project.rule_path]
    for layer in project.layers:
        if layer.skills_dir.is_dir():
            scan_files.extend(
                p for p in layer.skills_dir.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"
            )

    for f in scan_files:
        if f.is_file() and f.suffix.lower() in TEXT_SUFFIXES:
            if SECRET.search(f.read_text(encoding="utf-8", errors="ignore")):
                err(f, "检测到疑似硬编码密钥或凭证")
    return issues
