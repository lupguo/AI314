import shutil
import unittest

from helpers import ROOT, blueprint_md, make_tree, principle_md, skill_md

from ai314build import model, validate


def issues(root):
    return validate.validate(model.load(root))


def errors(root):
    return [i for i in issues(root) if i.level == "error"]


class ValidateTest(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_valid_tree_and_real_repo_have_no_issues(self):
        self.assertEqual(issues(self.root), [])
        self.assertEqual(issues(ROOT), [])

    def test_ignores_principles_readme(self):
        names = [p.scenario for p in model.load(self.root).principles]
        self.assertEqual(names, ["security"])

    def test_flags_bad_semver(self):
        t = self.root / "ai314.toml"
        t.write_text(t.read_text(encoding="utf-8").replace('"1.2.3"', '"v1.2"'), encoding="utf-8")
        self.assertTrue(any("semver" in i.msg for i in errors(self.root)))

    def test_flags_name_mismatch_and_short_description(self):
        d = self.root / "content/commands/cmd-x"
        d.mkdir()
        (d / "SKILL.md").write_text(skill_md("wrong-name", desc="短"), encoding="utf-8")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("不一致" in m for m in msgs), msgs)

        (d / "SKILL.md").write_text(skill_md("cmd-x", desc="短"), encoding="utf-8")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("description" in m for m in msgs), msgs)

    def test_flags_bad_layer_prefix(self):
        t = self.root / "ai314.toml"
        t.write_text(
            t.read_text(encoding="utf-8")
            + '\n[[layers]]\nid = "ext"\nskills_dir = "content/ext"\nprefix = "ext-"\n',
            encoding="utf-8",
        )
        d = self.root / "content/ext/bad"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(skill_md("bad"), encoding="utf-8")
        self.assertTrue(any("ext-" in i.msg for i in errors(self.root)))

    def test_flags_invalid_principle_frontmatter(self):
        p = self.root / "content/principles/api.md"
        p.write_text(principle_md("other", "涉及后端接口契约设计时"), encoding="utf-8")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("不一致" in m for m in msgs), msgs)

        p.write_text(principle_md("api", "短"), encoding="utf-8")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("triggers" in m for m in msgs), msgs)

    def test_flags_duplicate_principle_scenario(self):
        p = self.root / "content/principles/dup.md"
        p.write_text(principle_md("security", "涉及重复场景校验的测试描述"), encoding="utf-8")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("不一致" in m for m in msgs), msgs)

    def test_flags_secrets_in_py_js_and_principles(self):
        fake_key = "sk-" + "a" * 24
        (self.root / "content/workflows/spec/helper.py").write_text(f'KEY = "{fake_key}"\n', encoding="utf-8")
        (self.root / "content/workflows/spec/helper.js").write_text(f'const k = "{fake_key}";\n', encoding="utf-8")
        (self.root / "content/principles/leak.md").write_text(
            principle_md("leak", "测试密钥扫描覆盖场景原则", f"token={fake_key}\n"), encoding="utf-8"
        )
        paths = {i.path for i in errors(self.root) if "密钥" in i.msg}
        self.assertIn("content/workflows/spec/helper.py", paths)
        self.assertIn("content/workflows/spec/helper.js", paths)
        self.assertIn("content/principles/leak.md", paths)

    def test_no_line_or_token_budget_errors_or_warnings(self):
        long_rule = "# Rule\n" + ("这是一段很长的中文规则内容。\n" * 80)
        long_skill = skill_md("spec", "当需要对齐需求并生成 Spec 时使用。", "这是一段很长的技能说明。\n" * 100)
        (self.root / "content/constitution/CONSTITUTION_L0.md").write_text(long_rule, encoding="utf-8")
        (self.root / "content/workflows/spec/SKILL.md").write_text(long_skill, encoding="utf-8")
        self.assertEqual(issues(self.root), [])

    def test_optional_stacks_validation(self):
        sroot = make_tree(with_stacks=True)
        try:
            self.assertEqual(issues(sroot), [])
            bad = sroot / "content/stacks/thin"
            bad.mkdir()
            (bad / "BLUEPRINT.md").write_text(blueprint_md("thin", "missing\n"), encoding="utf-8")
            self.assertTrue(any("## 1." in i.msg for i in errors(sroot)))
        finally:
            shutil.rmtree(sroot, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
