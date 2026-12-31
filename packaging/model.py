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
    manual_only: bool | tuple[str, ...] = False
    index_in_rule: bool = False
    manual_only_error: str | None = None


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    layer_id: str
    src_dir: Path
    dir_name: str
    manual_only: bool = False
    index_in_rule: bool = False
    has_disable_model_invocation: bool = False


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

    @property
    def principles(self) -> list[Skill]:
        return [s for s in self.skills if s.index_in_rule]

    @property
    def core_skills(self) -> list[Skill]:
        return [s for s in self.skills if not s.index_in_rule]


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


def _parse_manual_only(raw: object) -> tuple[bool | tuple[str, ...], str | None]:
    """显式区分 bool 与字符串列表，避免 bool(raw) 把非空 list/str 静默强转为 True。"""
    if raw is None:
        return False, None
    if isinstance(raw, bool):
        return raw, None
    if isinstance(raw, list):
        items: list[str] = []
        seen: set[str] = set()
        for item in raw:
            if not isinstance(item, str) or not item.strip() or item != item.strip():
                return (), "manual_only 列表元素必须是非空且无首尾空白的字符串"
            if item in seen:
                return (), f"manual_only 列表包含重复技能名 '{item}'"
            seen.add(item)
            items.append(item)
        return tuple(items), None
    return False, "manual_only 必须是布尔值或字符串列表"


def load(root: Path) -> Project:
    root = Path(root).resolve()
    cfg = tomllib.loads((root / "ai314.toml").read_text(encoding="utf-8"))
    plugin = cfg["plugin"]
    proj = Project(
        root=root,
        name=plugin["name"],
        version=str(plugin["version"]),
        description=plugin.get("description", ""),
        author=plugin.get("author", ""),
        repository=plugin.get("repository", ""),
        rule_path=root / cfg["rule"]["source"],
    )
    for raw in cfg.get("layers", []):
        manual_only, manual_only_error = _parse_manual_only(raw.get("manual_only"))
        layer = Layer(
            id=raw["id"],
            skills_dir=root / raw["skills_dir"],
            prefix=raw.get("prefix", ""),
            manual_only=manual_only,
            index_in_rule=bool(raw.get("index_in_rule", False)),
            manual_only_error=manual_only_error,
        )
        proj.layers.append(layer)
        if not layer.skills_dir.is_dir():
            continue
        for skill_md in sorted(layer.skills_dir.glob("*/SKILL.md")):
            meta = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
            name = meta.get("name", "")
            dir_name = skill_md.parent.name
            skill_key = name or dir_name
            is_manual = (
                layer.manual_only is True
                or (isinstance(layer.manual_only, tuple) and skill_key in layer.manual_only)
            )
            proj.skills.append(
                Skill(
                    name=name,
                    description=meta.get("description", ""),
                    layer_id=layer.id,
                    src_dir=skill_md.parent,
                    dir_name=dir_name,
                    manual_only=is_manual,
                    index_in_rule=layer.index_in_rule,
                    has_disable_model_invocation="disable-model-invocation" in meta,
                )
            )
    return proj
