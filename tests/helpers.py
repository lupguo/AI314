"""测试夹具：在临时目录中构造最小 AI314 v3 源码树。"""
import sys
import tempfile
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TOML = """
[plugin]
name = "ai314"
version = "1.2.3"
description = "demo"
author = "tester"
repository = "https://example.com/ai314"

[rule]
source = "content/constitution/CONSTITUTION_L0.md"

[[layers]]
id = "skills"
skills_dir = "content/skills"
prefix = ""
manual_only = ["init", "ship"]

[[layers]]
id = "principles"
skills_dir = "content/principles"
prefix = "principle-"
manual_only = true
index_in_rule = true
"""

RULE = '# 底线\n\n第一条 "引号" 与 \\反斜杠\\ 与\ttab。\n'


def skill_md(name: str, desc: str = "当执行某项工程任务时使用此技能。", body: str = "正文\n") -> str:
    return f"---\nname: {name}\ndescription: {desc}\n---\n\n# T\n\n{body}"


def make_tree() -> Path:
    root = Path(tempfile.mkdtemp(prefix="ai314-test-"))
    (root / "ai314.toml").write_text(textwrap.dedent(TOML), encoding="utf-8")
    (root / "content/constitution").mkdir(parents=True)
    (root / "content/constitution/CONSTITUTION_L0.md").write_text(RULE, encoding="utf-8")

    principles = root / "content/principles"
    principles.mkdir(parents=True)
    (principles / "README.md").write_text("# 说明文档应被忽略\n", encoding="utf-8")
    sec = principles / "principle-security"
    sec.mkdir()
    (sec / "SKILL.md").write_text(
        skill_md("principle-security", "涉及认证鉴权、凭证管理或输入注入风险时应用。"),
        encoding="utf-8",
    )

    skills = root / "content/skills"
    for name, desc in (
        ("spec", "当需要对齐需求并生成 Spec 时使用。"),
        ("verify", "当需要实证验收、根因排障或独立盲审时使用。"),
        ("init", "仅显式 /ai314:init：初始化新项目契约。"),
        ("ship", "仅显式 /ai314:ship：按 Spec 执行并自动验收。"),
    ):
        d = skills / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(skill_md(name, desc), encoding="utf-8")
    return root
