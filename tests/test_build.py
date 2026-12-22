import shutil
import unittest

from helpers import make_tree, skill_md

from ai314build import build, model


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()
        self.out = self.root / "dist"

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_load_reads_version_layers_and_stacks(self):
        p = model.load(self.root)
        self.assertEqual(p.name, "ai314")
        self.assertEqual(p.version, "1.2.3")
        self.assertEqual(sorted(s.name for s in p.skills), ["init", "spec"])
        spec = next(s for s in p.skills if s.name == "spec")
        init = next(s for s in p.skills if s.name == "init")
        self.assertFalse(spec.manual_only)
        self.assertTrue(init.manual_only)
        self.assertEqual(p.stacks_target_skill, "init")
        self.assertEqual([st.name for st in p.stacks], ["go-microservice"])

    def test_render_rule_has_version_without_forced_index(self):
        text = build.render_rule(model.load(self.root))
        self.assertTrue(text.startswith("# 底线\n\n> AI314 宪法版本：v1.2.3\n"))
        self.assertNotIn("ai314:spec", text)
        self.assertNotIn("AI314:SKILL-INDEX", text)

    def test_render_rule_replaces_index_when_placeholder_present(self):
        rule = self.root / "content/constitution/CONSTITUTION_L0.md"
        rule.write_text("# 底线\n\n<!-- AI314:SKILL-INDEX -->\n", encoding="utf-8")
        text = build.render_rule(model.load(self.root))
        self.assertIn("`ai314:spec`", text)
        self.assertIn("`ai314:init`", text)
        self.assertNotIn("AI314:SKILL-INDEX", text)

    def test_stacks_bundled_under_init_not_top_level_skills(self):
        build.build_all(model.load(self.root), self.out, ["claude", "antigravity"])
        for plat in ("claude", "antigravity"):
            bp = self.out / plat / "skills/init/stacks/go-microservice/BLUEPRINT.md"
            tpl = self.out / plat / "skills/init/stacks/go-microservice/Makefile.tpl"
            self.assertTrue(bp.is_file(), plat)
            self.assertEqual(tpl.read_text(encoding="utf-8"), "test:\n\tgo test ./...\n")
            self.assertFalse((self.out / plat / "skills/go-microservice").exists(), plat)
            self.assertFalse((self.out / plat / "skills/stack-go-microservice").exists(), plat)

    def test_rebuild_removes_stale_skill(self):
        build.build_all(model.load(self.root), self.out, ["claude", "antigravity"])
        shutil.rmtree(self.root / "content/workflows/spec")
        build.build_all(model.load(self.root), self.out, ["claude", "antigravity"])
        for plat in ("claude", "antigravity"):
            self.assertFalse((self.out / plat / "skills/spec").exists(), plat)
            self.assertTrue((self.out / plat / "skills/init/SKILL.md").exists(), plat)

    def test_unknown_platform_fails(self):
        with self.assertRaises(SystemExit):
            build.build_all(model.load(self.root), self.out, ["nope"])

    def test_new_layer_needs_no_code_change(self):
        (self.root / "ai314.toml").write_text(
            (self.root / "ai314.toml").read_text(encoding="utf-8")
            + '\n[[layers]]\nid = "L3-deploy"\nskills_dir = "content/L3"\nprefix = "deploy-"\n',
            encoding="utf-8",
        )
        d = self.root / "content/L3/deploy-appstore"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(skill_md("deploy-appstore", "当发布 App Store 时使用此技能。"), encoding="utf-8")
        build.build_all(model.load(self.root), self.out, ["claude"])
        self.assertTrue((self.out / "claude/skills/deploy-appstore/SKILL.md").exists())


if __name__ == "__main__":
    unittest.main()
