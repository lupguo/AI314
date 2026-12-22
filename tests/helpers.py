"""测试夹具：在临时目录中构造一个最小 AI314 v2 源码树。"""
import sys
import tempfile
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT / "build", ROOT, ROOT / "platforms/_common"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

TOML = """
[plugin]
name = "ai314"
version = "1.2.3"
description = "demo"
author = "tester"
repository = "https://example.com/ai314"

[rule]
source = "content/constitution/CONSTITUTION_L0.md"

[stacks]
dir = "content/stacks"
target_skill = "init"

[[layers]]
id = "workflows"
skills_dir = "content/workflows"
prefix = ""
manual_only = false

[[layers]]
id = "commands"
skills_dir = "content/commands"
prefix = ""
manual_only = true
"""

RULE = '# 底线\n\n第一条 "引号" 与 \\反斜杠\\ 与\ttab。\n'


def skill_md(name: str, desc: str = "当执行某项工程任务时使用此技能。", body: str = "正文\n") -> str:
    return f"---\nname: {name}\ndescription: {desc}\n---\n\n# T\n\n{body}"


def blueprint_md(name: str, body: str = "## 1.\n## 2.\n## 3.\n## 4.\n") -> str:
    return f"# {name} 蓝图\n\n{body}"


def make_tree() -> Path:
    root = Path(tempfile.mkdtemp(prefix="ai314-test-"))
    (root / "ai314.toml").write_text(textwrap.dedent(TOML), encoding="utf-8")
    (root / "content/constitution").mkdir(parents=True)
    (root / "content/constitution/CONSTITUTION_L0.md").write_text(RULE, encoding="utf-8")
    spec = root / "content/workflows/spec"
    spec.mkdir(parents=True)
    (spec / "SKILL.md").write_text(skill_md("spec", "当需要对齐需求并生成 SPEC 时使用。"), encoding="utf-8")
    init = root / "content/commands/init"
    init.mkdir(parents=True)
    (init / "SKILL.md").write_text(skill_md("init", "仅当用户显式调用 /ai314:init 时使用。"), encoding="utf-8")
    go = root / "content/stacks/go-microservice"
    go.mkdir(parents=True)
    (go / "BLUEPRINT.md").write_text(blueprint_md("go-microservice"), encoding="utf-8")
    (go / "Makefile.tpl").write_text("test:\n\tgo test ./...\n", encoding="utf-8")
    return root
