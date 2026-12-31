import io
import shutil
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from helpers import ROOT, make_tree

from ai314build import build, cli, model


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_render_rule_inserts_version_line(self):
        rendered = build.render_rule(model.load(self.root))
        self.assertTrue(rendered.startswith("# 底线\n\n> AI314 宪法版本：v1.2.3\n"))

    def test_append_principles_index(self):
        proj = model.load(self.root)
        text = build.append_principles_index("# 规则\n", proj, "/abs/principles")
        self.assertIn("## 场景原则索引（按需读取）", text)
        self.assertIn("/abs/principles", text)
        self.assertIn("`security.md`", text)

    def test_copy_principles_and_optional_stacks(self):
        sroot = make_tree(with_stacks=True)
        try:
            proj = model.load(sroot)
            out = sroot / "out"
            build.copy_principles(proj, out / "principles")
            build.copy_skills(proj, out / "skills", inject_disable_model_invocation=False)
            build.copy_stacks(proj, out / "skills")
            self.assertTrue((out / "principles/security.md").is_file())
            self.assertTrue((out / "skills/init/stacks/go-microservice/BLUEPRINT.md").is_file())
        finally:
            shutil.rmtree(sroot, ignore_errors=True)

    def test_build_all_cleans_stale_outputs_and_writes_gitignore(self):
        out = self.root / "dist"
        stale = out / "claude/skills/obsolete"
        stale.mkdir(parents=True)
        (stale / "SKILL.md").write_text("old", encoding="utf-8")
        build.build_all(model.load(self.root), out, ["claude"])
        self.assertFalse(stale.exists())
        self.assertEqual((out / ".gitignore").read_text(encoding="utf-8"), "config.toml\ndata/\n")

    def test_cli_validate_and_build_summary(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["validate", "--root", str(self.root)]), 0)
        self.assertIn("4 个技能，1 条场景原则", buf.getvalue())

    def test_repo_content_hygiene_and_archived_stacks(self):
        content_dir = ROOT / "content"
        forbidden = ("docs/ai314/base", "subagent-models", "[models.", ".ai314/", "VERIFY.md")
        for f in content_dir.rglob("*"):
            if f.is_file() and f.suffix in {".md", ".toml", ".sh", ".py"}:
                text = f.read_text(encoding="utf-8")
                for token in forbidden:
                    self.assertNotIn(token, text, f"{f} 残留禁用引用: {token}")
        l0 = (content_dir / "constitution/CONSTITUTION_L0.md").read_text(encoding="utf-8")
        self.assertNotIn("make dev", l0)
        self.assertTrue(l0.startswith("# AI314 工程原则"))
        self.assertIn("## 0. 语言约束（最高优先级）", l0)

        archived = {p.name for p in (ROOT / "backup/stacks").iterdir() if p.is_dir()}
        self.assertEqual(
            archived,
            {"go-microservice", "web-admin", "ios-app", "macos-menubar", "crawler-script"},
        )
        self.assertFalse((content_dir / "stacks").exists())


if __name__ == "__main__":
    unittest.main()
