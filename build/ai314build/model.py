"""内容模型：把 ai314.toml + content/ 解析为平台无关的 Project。"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Layer:
    id: str
    skills_dir: Path
    prefix: str
    manual_only: bool = False


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    layer_id: str
    src_dir: Path
    dir_name: str
    manual_only: bool = False


@dataclass(frozen=True)
class Principle:
    scenario: str
    triggers: str
    src_path: Path
    file_stem: str


@dataclass(frozen=True)
class Stack:
    name: str
    src_dir: Path
    blueprint_path: Path


@dataclass
class Project:
    root: Path
    name: str
    version: str
    description: str
    author: str
    repository: str
    rule_path: Path
    layers: list[Layer] = field(default_factory=list)
    skills: list[Skill] = field(default_factory=list)
    principles_dir: Path | None = None
    principles: list[Principle] = field(default_factory=list)
    stacks_dir: Path | None = None
    stacks_target_skill: str = ""
    stacks: list[Stack] = field(default_factory=list)


def parse_frontmatter(text: str) -> dict[str, str]:
    """解析顶部 `---` 块中的单行 `key: value`；无 frontmatter 返回空字典。"""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    meta: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return meta
        key, sep, value = line.partition(":")
        if sep and key.strip() and not key.startswith((" ", "\t")):
            meta[key.strip()] = value.strip().strip('"').strip("'")
    return {}  # 未闭合视为无 frontmatter


def load(root: Path) -> Project:
    root = Path(root).resolve()
    cfg = tomllib.loads((root / "ai314.toml").read_text(encoding="utf-8"))
    plugin = cfg["plugin"]
    principles_cfg = cfg.get("principles") or {}
    stacks_cfg = cfg.get("stacks") or {}
    proj = Project(
        root=root,
        name=plugin["name"],
        version=str(plugin["version"]),
        description=plugin.get("description", ""),
        author=plugin.get("author", ""),
        repository=plugin.get("repository", ""),
        rule_path=root / cfg["rule"]["source"],
        principles_dir=(root / principles_cfg["dir"]) if principles_cfg.get("dir") else None,
        stacks_dir=(root / stacks_cfg["dir"]) if stacks_cfg.get("dir") else None,
        stacks_target_skill=stacks_cfg.get("target_skill", ""),
    )
    for raw in cfg.get("layers", []):
        layer = Layer(
            raw["id"],
            root / raw["skills_dir"],
            raw.get("prefix", ""),
            bool(raw.get("manual_only", False)),
        )
        proj.layers.append(layer)
        if not layer.skills_dir.is_dir():
            continue
        for skill_md in sorted(layer.skills_dir.glob("*/SKILL.md")):
            meta = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
            proj.skills.append(
                Skill(
                    name=meta.get("name", ""),
                    description=meta.get("description", ""),
                    layer_id=layer.id,
                    src_dir=skill_md.parent,
                    dir_name=skill_md.parent.name,
                    manual_only=layer.manual_only,
                )
            )
    if proj.principles_dir and proj.principles_dir.is_dir():
        for md in sorted(proj.principles_dir.glob("*.md")):
            if md.name.lower() == "readme.md":
                continue
            meta = parse_frontmatter(md.read_text(encoding="utf-8"))
            proj.principles.append(
                Principle(
                    scenario=meta.get("scenario", ""),
                    triggers=meta.get("triggers", ""),
                    src_path=md,
                    file_stem=md.stem,
                )
            )
    if proj.stacks_dir and proj.stacks_dir.is_dir():
        for entry in sorted(proj.stacks_dir.iterdir()):
            if entry.is_dir() and not entry.name.startswith("."):
                proj.stacks.append(Stack(entry.name, entry, entry / "BLUEPRINT.md"))
    return proj
