import io
import shutil
import unittest
from contextlib import redirect_stdout

from helpers import ROOT, make_tree

from packaging import builder, cli, model


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_discover_platforms(self):
        self.assertEqual(builder.discover_platforms(), ("antigravity", "claude"))

    def test_render_rule_inserts_version_line(self):
        rendered = builder.render_rule(model.load(self.root))
        self.assertTrue(rendered.startswith("# 底线\n\n> AI314 宪法版本：v1.2.3\n"))

    def test_append_principles_index(self):
        proj = model.load(self.root)
        text = builder.append_principles_index("# 规则\n", proj, "/abs/skills")
        self.assertIn("## 场景原则索引（按需读取）", text)
        self.assertIn("/abs/skills", text)
        self.assertIn("`principle-security/SKILL.md`", text)

    def test_build_all_cleans_stale_outputs_and_no_gitignore(self):
        out = self.root / "packaging/dist"
        stale = out / "claude/skills/obsolete"
        stale.mkdir(parents=True)
        (stale / "SKILL.md").write_text("old", encoding="utf-8")
        builder.build_all(model.load(self.root), out, ["claude"])
        self.assertFalse(stale.exists())
        self.assertFalse((out / ".gitignore").exists())

    def test_cli_validate_and_build_summary(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["validate", "--root", str(self.root)]), 0)
        self.assertIn("4 个核心技能，1 条场景原则技能（共 5 个技能），版本 v1.2.3", buf.getvalue())

        out = self.root / "out-dist"
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["build", "--root", str(self.root), "--out", str(out)]), 0)
        self.assertIn("构建完成：v1.2.3", buf.getvalue())
        self.assertIn("4 个核心技能，1 条场景原则技能", buf.getvalue())
        self.assertTrue((out / "claude/.claude-plugin/plugin.json").is_file())
        self.assertTrue((out / "antigravity/.antigravity-plugin/plugin.json").is_file())

    def test_repo_content_hygiene_and_legacy_dirs_removed(self):
        content_dir = ROOT / "content"
        forbidden = (
            "docs/ai314/base", "subagent-models", "[models.", ".ai314/", "VERIFY.md",
            "docs/base/UserCases", "core_ucase", "unslop", "外科手术", "精简正交",
        )
        for f in content_dir.rglob("*"):
            if f.is_file() and f.suffix in {".md", ".toml", ".sh", ".py"}:
                text = f.read_text(encoding="utf-8")
                for token in forbidden:
                    self.assertNotIn(token, text, f"{f} 残留禁用引用: {token}")
        l0 = (content_dir / "constitution/CONSTITUTION_L0.md").read_text(encoding="utf-8")
        self.assertNotIn("make dev", l0)
        self.assertTrue(l0.startswith("# AI314 工程原则"))
        self.assertIn("## 0. 语言约束（最高优先级）", l0)
        self.assertLessEqual(len(l0.splitlines()), 28)

        for legacy in (
            "build", "platforms", "scripts", "backup", "dist", ".github/workflows/release.yml",
            "content/workflows", "content/commands", "docs/base/UserCases",
        ):
            self.assertFalse((ROOT / legacy).exists(), f"遗留路径应已删除: {legacy}")
        self.assertTrue((ROOT / "docs/ucases/smoke_uc.md").is_file())
        self.assertTrue((ROOT / "docs/ucases/core_uc.md").is_file())
        self.assertFalse((content_dir / "stacks").exists())
        scattered = [
            p.name for p in (content_dir / "principles").iterdir()
            if p.is_file() and p.name.lower() != "readme.md"
        ]
        self.assertEqual(scattered, [])


if __name__ == "__main__":
    unittest.main()
