"""构建编排：渲染宪法与场景原则索引，自动发现并调用各平台适配器。"""
from __future__ import annotations

import importlib
import re
import shutil
from pathlib import Path

from .model import Project

INDEX_MARK = "<!-- AI314:SKILL-INDEX -->"
PLATFORMS_DIR = Path(__file__).resolve().parent / "platforms"


def discover_platforms() -> tuple[str, ...]:
    """扫描 packaging/platforms/ 下含 adapter.py 的子目录并返回有序平台名。"""
    if not PLATFORMS_DIR.is_dir():
        return ()
    return tuple(
        sorted(
            entry.name
            for entry in PLATFORMS_DIR.iterdir()
            if entry.is_dir()
            and not entry.name.startswith(("_", "."))
            and (entry / "adapter.py").is_file()
        )
    )


PLATFORMS = discover_platforms()


def render_index(project: Project) -> str:
    rows = ["| 技能 | 层 | 触发时机与适用范围 |", "| :-- | :-- | :-- |"]
    for s in project.skills:
        desc = s.description.replace("|", "\\|")
        rows.append(f"| `{project.name}:{s.name}` | {s.layer_id} | {desc} |")
    return "\n".join(rows)


def render_rule(project: Project) -> str:
    """在一级标题后插入版本行；仅当宪法含索引占位符时替换为技能表。"""
    text = project.rule_path.read_text(encoding="utf-8")
    version_line = f"> AI314 宪法版本：v{project.version}"
    m = re.match(r"(# [^\n]*\n)", text)
    if m:
        text = f"{m.group(1)}\n{version_line}\n{text[m.end():]}"
    else:
        text = f"{version_line}\n\n{text}"
    if INDEX_MARK in text:
        text = text.replace(INDEX_MARK, render_index(project))
    return text


def render_principles_index(project: Project, principles_dir_hint: str) -> str:
    """生成轻量场景原则索引表（按需读取，不注入正文）。"""
    if not project.principles:
        return ""
    rows = [
        "## 场景原则索引（按需读取）",
        f"> 场景原则目录：`{principles_dir_hint}`（命中下述场景时再读取对应文件，未命中不读）",
        "",
        "| 场景文件 | 触发场景 |",
        "| :-- | :-- |",
    ]
    for p in project.principles:
        triggers = p.triggers.replace("|", "\\|")
        rows.append(f"| `{p.src_path.name}` | {triggers} |")
    return "\n".join(rows)


def append_principles_index(rule_text: str, project: Project, principles_dir_hint: str) -> str:
    """若存在场景原则，则在规则末尾追加索引表；否则原样返回。"""
    index = render_principles_index(project, principles_dir_hint)
    if not index:
        return rule_text
    return f"{rule_text.rstrip()}\n\n{index}\n"


def _inject_frontmatter_field(text: str, key: str, value: str) -> str:
    """若 SKILL.md 顶部有闭合 frontmatter 且尚未含 key，则在闭合 `---` 前插入。"""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return text
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            if any(re.match(rf"^{re.escape(key)}\s*:", l) for l in lines[1:i]):
                return text
            newline = "\n" if lines[0].endswith("\n") else ""
            lines.insert(i, f"{key}: {value}{newline}")
            return "".join(lines)
    return text


def copy_skills(
    project: Project,
    dest: Path,
    *,
    inject_disable_model_invocation: bool = False,
) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for s in project.skills:
        target = dest / s.name
        shutil.copytree(s.src_dir, target, ignore=shutil.ignore_patterns(".DS_Store"))
        if inject_disable_model_invocation and s.manual_only:
            md = target / "SKILL.md"
            md.write_text(
                _inject_frontmatter_field(md.read_text(encoding="utf-8"), "disable-model-invocation", "true"),
                encoding="utf-8",
            )


def copy_principles(project: Project, dest: Path) -> None:
    """把场景原则文件拷贝至插件产物的 principles/ 目录。"""
    if not project.principles:
        return
    dest.mkdir(parents=True, exist_ok=True)
    for p in project.principles:
        shutil.copy2(p.src_path, dest / p.src_path.name)


def build_all(project: Project, out: Path, platforms: list[str] | None = None) -> None:
    available = discover_platforms()
    plats = list(available) if platforms is None else platforms
    unknown = [p for p in plats if p not in available]
    if unknown:
        raise SystemExit(f"未知平台: {unknown}，可选 {list(available)}")
    rule_text = render_rule(project)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for plat in plats:
        target = out / plat
        if target.exists():
            shutil.rmtree(target)  # 每次全量重建，避免残留已删除技能
        target.mkdir(parents=True)
        adapter = importlib.import_module(f"packaging.platforms.{plat}.adapter")
        adapter.write(project, rule_text, target)
