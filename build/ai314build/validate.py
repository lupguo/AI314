"""内容校验：结构、命名、栈蓝图、敏感信息、版本号。"""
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
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
STACK_SECTIONS = ("## 1.", "## 2.", "## 3.", "## 4.")
MAX_RULE_LINES_WARN = 35
MAX_RULE_TOKENS_WARN = 600
MAX_SKILL_LINES_WARN = 45
MAX_SKILL_TOKENS_WARN = 600
MAX_BLUEPRINT_LINES_WARN = 60
MAX_LINES_WARN = MAX_BLUEPRINT_LINES_WARN
TEXT_SUFFIXES = {".md", ".tpl", ".html", ".sh", ".txt", ".toml", ".json", ".yaml", ".yml", ""}


@dataclass(frozen=True)
class BudgetSummary:
    rule_lines: int
    rule_tokens: int
    skills_lines: int
    skills_tokens: int
    total_lines: int
    total_tokens: int


def estimate_tokens(text: str) -> int:
    cjk = len(CJK_RE.findall(text))
    other = len(text) - cjk
    return round(cjk * 1.1 + other * 0.28)


def _line_count(text: str) -> int:
    return text.count("\n") + 1


def budget_summary(project: Project) -> BudgetSummary:
    if project.rule_path.is_file():
        rt = project.rule_path.read_text(encoding="utf-8")
        r_lines, r_tok = _line_count(rt), estimate_tokens(rt)
    else:
        r_lines = r_tok = 0
    s_lines = s_tok = 0
    for s in project.skills:
        md = s.src_dir / "SKILL.md"
        if md.is_file():
            st = md.read_text(encoding="utf-8")
            s_lines += _line_count(st)
            s_tok += estimate_tokens(st)
    return BudgetSummary(
        rule_lines=r_lines,
        rule_tokens=r_tok,
        skills_lines=s_lines,
        skills_tokens=s_tok,
        total_lines=r_lines + s_lines,
        total_tokens=r_tok + s_tok,
    )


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


def _check_stacks(project: Project, seen: dict[str, Path], err, warn) -> None:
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
        n = _line_count(text)
        if n > MAX_BLUEPRINT_LINES_WARN:
            warn(st.blueprint_path, f"共 {n} 行，建议控制在 {MAX_BLUEPRINT_LINES_WARN} 行内")


def validate(project: Project) -> list[Issue]:
    issues: list[Issue] = []

    def err(p: Path, msg: str) -> None:
        issues.append(Issue("error", _rel(project, p), msg))

    def warn(p: Path, msg: str) -> None:
        issues.append(Issue("warn", _rel(project, p), msg))

    if not SEMVER.match(project.version):
        err(project.root / "ai314.toml", f"version '{project.version}' 不是 semver (x.y.z)")
    if not project.rule_path.is_file():
        err(project.rule_path, "宪法源文件不存在")
    else:
        rt = project.rule_path.read_text(encoding="utf-8")
        rn = _line_count(rt)
        if rn > MAX_RULE_LINES_WARN:
            warn(project.rule_path, f"共 {rn} 行，建议控制在 {MAX_RULE_LINES_WARN} 行内")
        rtok = estimate_tokens(rt)
        if rtok > MAX_RULE_TOKENS_WARN:
            warn(project.rule_path, f"估算 {rtok} token，建议控制在 {MAX_RULE_TOKENS_WARN} token 内")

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
        text = md.read_text(encoding="utf-8")
        if prefix == "stack-":
            _check_sections(text, md, err)
        n = _line_count(text)
        if n > MAX_SKILL_LINES_WARN:
            warn(md, f"共 {n} 行，建议控制在 {MAX_SKILL_LINES_WARN} 行内")
        tok = estimate_tokens(text)
        if tok > MAX_SKILL_TOKENS_WARN:
            warn(md, f"估算 {tok} token，建议控制在 {MAX_SKILL_TOKENS_WARN} token 内")

    _check_stacks(project, seen, err, warn)

    scan_files = [
        project.rule_path,
        *(p for s in project.skills for p in s.src_dir.rglob("*") if p.is_file()),
        *(p for st in project.stacks for p in st.src_dir.rglob("*") if p.is_file()),
    ]
    for f in scan_files:
        if f.is_file() and f.suffix in TEXT_SUFFIXES:
            if SECRET.search(f.read_text(encoding="utf-8", errors="ignore")):
                err(f, "检测到疑似硬编码密钥或凭证")
    return issues
