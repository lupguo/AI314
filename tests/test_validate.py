import io
import shutil
import unittest
from contextlib import redirect_stdout

from helpers import blueprint_md, make_tree, skill_md

from ai314build import cli, model, validate


def errors(root):
    return [i for i in validate.validate(model.load(root)) if i.level == "error"]


def warns(root):
    return [i for i in validate.validate(model.load(root)) if i.level == "warn"]


class ValidateTest(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_clean_tree_has_no_errors(self):
        self.assertEqual(errors(self.root), [])

    def test_validate_flags_name_mismatch(self):
        d = self.root / "content/commands/cmd-a"
        d.mkdir()
        (d / "SKILL.md").write_text(skill_md("cmd-b"), encoding="utf-8")
        self.assertTrue(any("目录名" in i.msg for i in errors(self.root)))

    def test_validate_flags_secret_in_skill(self):
        p = self.root / "content/workflows/spec/SKILL.md"
        p.write_text(p.read_text(encoding="utf-8") + "\ntoken ghp_" + "a" * 30 + "\n", encoding="utf-8")
        self.assertTrue(any("密钥" in i.msg for i in errors(self.root)))

    def test_validate_flags_secret_in_stack(self):
        p = self.root / "content/stacks/go-microservice/BLUEPRINT.md"
        p.write_text(p.read_text(encoding="utf-8") + "\ntoken ghp_" + "b" * 30 + "\n", encoding="utf-8")
        self.assertTrue(any("密钥" in i.msg for i in errors(self.root)))

    def test_validate_flags_bad_version(self):
        t = self.root / "ai314.toml"
        t.write_text(t.read_text(encoding="utf-8").replace('"1.2.3"', '"v1.2"'), encoding="utf-8")
        self.assertTrue(any("semver" in i.msg for i in errors(self.root)))

    def test_validate_flags_short_description(self):
        d = self.root / "content/commands/cmd-x"
        d.mkdir()
        (d / "SKILL.md").write_text(skill_md("cmd-x", desc="短"), encoding="utf-8")
        self.assertTrue(any("description" in i.msg for i in errors(self.root)))

    def test_validate_flags_bad_prefix(self):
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

    def test_validate_flags_missing_blueprint(self):
        (self.root / "content/stacks/empty-stack").mkdir()
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("BLUEPRINT.md" in m for m in msgs), msgs)

    def test_validate_flags_missing_blueprint_sections(self):
        d = self.root / "content/stacks/thin-stack"
        d.mkdir()
        (d / "BLUEPRINT.md").write_text(blueprint_md("thin-stack", "nothing\n"), encoding="utf-8")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("## 1." in m for m in msgs), msgs)

    def test_validate_flags_missing_stacks_target_skill(self):
        shutil.rmtree(self.root / "content/commands/init")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("init" in m and "target_skill" in m for m in msgs), msgs)

    def test_estimate_tokens_empty_and_mixed(self):
        self.assertEqual(validate.estimate_tokens(""), 0)
        self.assertEqual(validate.estimate_tokens("中文测试"), round(4 * 1.1))
        self.assertEqual(validate.estimate_tokens("abc 中文"), round(2 * 1.1 + 4 * 0.28))

    def test_validate_warns_rule_lines_and_tokens_not_error(self):
        p = self.root / "content/constitution/CONSTITUTION_L0.md"
        p.write_text("# Rule\n" + ("中" * 20 + "\n") * 36, encoding="utf-8")
        self.assertEqual(errors(self.root), [])
        ws = [i for i in warns(self.root) if i.path.endswith("CONSTITUTION_L0.md")]
        self.assertTrue(any("行" in i.msg for i in ws), ws)
        self.assertTrue(any("token" in i.msg for i in ws), ws)

    def test_validate_warns_skill_lines_and_tokens_not_error(self):
        p = self.root / "content/workflows/spec/SKILL.md"
        p.write_text(skill_md("spec", "当需要对齐需求并生成 SPEC 时使用。", ("中" * 20 + "\n") * 46), encoding="utf-8")
        self.assertEqual(errors(self.root), [])
        ws = [i for i in warns(self.root) if i.path.endswith("spec/SKILL.md")]
        self.assertTrue(any("行" in i.msg for i in ws), ws)
        self.assertTrue(any("token" in i.msg for i in ws), ws)

    def test_validate_blueprint_checks_lines_not_tokens(self):
        p = self.root / "content/stacks/go-microservice/BLUEPRINT.md"
        p.write_text(blueprint_md("go-microservice", "## 1.\n## 2.\n## 3.\n## 4.\n" + "中" * 700 + "\n"), encoding="utf-8")
        ws = [i for i in warns(self.root) if i.path.endswith("BLUEPRINT.md")]
        self.assertEqual(ws, [])
        p.write_text(blueprint_md("go-microservice", "## 1.\n## 2.\n## 3.\n## 4.\n" + "line\n" * 60), encoding="utf-8")
        ws = [i for i in warns(self.root) if i.path.endswith("BLUEPRINT.md")]
        self.assertEqual(len(ws), 1, ws)
        self.assertIn("行", ws[0].msg)

    def test_budget_summary_counts_and_handles_missing_files(self):
        proj = model.load(self.root)
        s = validate.budget_summary(proj)
        rule_text = proj.rule_path.read_text(encoding="utf-8")
        self.assertEqual(s.rule_lines, rule_text.count("\n") + 1)
        self.assertEqual(s.rule_tokens, validate.estimate_tokens(rule_text))
        self.assertEqual(s.total_lines, s.rule_lines + s.skills_lines)
        self.assertEqual(s.total_tokens, s.rule_tokens + s.skills_tokens)
        proj.rule_path.unlink()
        s2 = validate.budget_summary(proj)
        self.assertEqual(s2.rule_lines, 0)
        self.assertEqual(s2.rule_tokens, 0)
        self.assertEqual(s2.total_lines, s2.skills_lines)
        self.assertEqual(s2.total_tokens, s2.skills_tokens)

    def test_cli_validate_prints_budget_summary(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["validate", "--root", str(self.root)])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertRegex(out, r"L0 ~\d+ tok, 2 skills ~\d+ tok, core ~\d+ tok")


if __name__ == "__main__":
    unittest.main()
