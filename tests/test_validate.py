import shutil
import unittest

from helpers import ROOT, make_tree, skill_md

from packaging import model, validate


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
        names = [p.name for p in model.load(self.root).principles]
        self.assertEqual(names, ["principle-security"])

    def test_flags_bad_semver(self):
        t = self.root / "ai314.toml"
        t.write_text(t.read_text(encoding="utf-8").replace('"1.2.3"', '"v1.2"'), encoding="utf-8")
        self.assertTrue(any("semver" in i.msg for i in errors(self.root)))

    def test_flags_name_mismatch_and_short_description(self):
        d = self.root / "content/skills/cmd-x"
        d.mkdir()
        (d / "SKILL.md").write_text(skill_md("wrong-name", desc="短"), encoding="utf-8")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("不一致" in m for m in msgs), msgs)

        (d / "SKILL.md").write_text(skill_md("cmd-x", desc="短"), encoding="utf-8")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("description" in m for m in msgs), msgs)

    def test_flags_principle_prefix_required(self):
        d = self.root / "content/principles/api"
        d.mkdir()
        (d / "SKILL.md").write_text(skill_md("api", "涉及后端接口契约与数据库设计时应用。"), encoding="utf-8")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("principle-" in m for m in msgs), msgs)

    def test_flags_scattered_file_hidden_entry_and_missing_skill_md(self):
        (self.root / "content/principles/old-api.md").write_text("legacy\n", encoding="utf-8")
        (self.root / "content/skills/.hidden").write_text("hidden\n", encoding="utf-8")
        (self.root / "content/skills/empty-dir").mkdir()
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("散落文件" in m for m in msgs), msgs)
        self.assertTrue(any("隐藏条目" in m for m in msgs), msgs)
        self.assertTrue(any("缺少 SKILL.md" in m for m in msgs), msgs)

    def test_flags_missing_layer_dir(self):
        shutil.rmtree(self.root / "content/principles")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("目录不存在" in m for m in msgs), msgs)

    def test_flags_invalid_and_unknown_manual_only(self):
        t = self.root / "ai314.toml"
        orig = t.read_text(encoding="utf-8")

        t.write_text(orig.replace('["init", "ship"]', '"ship"'), encoding="utf-8")
        self.assertTrue(any("manual_only" in i.msg for i in errors(self.root)))

        t.write_text(orig.replace('["init", "ship"]', '["init", "init"]'), encoding="utf-8")
        self.assertTrue(any("重复" in i.msg for i in errors(self.root)))

        t.write_text(orig.replace('["init", "ship"]', '["init", "ghost"]'), encoding="utf-8")
        self.assertTrue(any("不存在的技能 'ghost'" in i.msg for i in errors(self.root)))

        t.write_text(orig.replace('["init", "ship"]', "[]"), encoding="utf-8")
        self.assertEqual(issues(self.root), [])

    def test_flags_disable_model_invocation_in_source_skill(self):
        md = self.root / "content/principles/principle-security/SKILL.md"
        text = md.read_text(encoding="utf-8").replace(
            "---\n\n#",
            "disable-model-invocation: true\n---\n\n#",
        )
        md.write_text(text, encoding="utf-8")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("disable-model-invocation" in m for m in msgs), msgs)

    def test_flags_duplicate_skill_name_across_layers(self):
        d = self.root / "content/principles/principle-dup"
        d.mkdir()
        (d / "SKILL.md").write_text(skill_md("principle-security", "涉及重复技能名校验的测试描述。"), encoding="utf-8")
        msgs = [i.msg for i in errors(self.root)]
        self.assertTrue(any("重复" in m for m in msgs), msgs)

    def test_flags_secrets_in_py_js_principles_and_readme(self):
        fake_key = "sk-" + "a" * 24
        (self.root / "content/skills/spec/helper.py").write_text(f'KEY = "{fake_key}"\n', encoding="utf-8")
        (self.root / "content/skills/spec/helper.js").write_text(f'const k = "{fake_key}";\n', encoding="utf-8")
        (self.root / "content/principles/README.md").write_text(f"token={fake_key}\n", encoding="utf-8")
        (self.root / "content/skills/README.MD").write_text(f"token={fake_key}\n", encoding="utf-8")
        leak_dir = self.root / "content/principles/principle-leak"
        leak_dir.mkdir()
        (leak_dir / "SKILL.md").write_text(
            skill_md("principle-leak", "测试密钥扫描覆盖场景原则技能。", f"token={fake_key}\n"),
            encoding="utf-8",
        )
        paths = {i.path for i in errors(self.root) if "密钥" in i.msg}
        self.assertIn("content/skills/spec/helper.py", paths)
        self.assertIn("content/skills/spec/helper.js", paths)
        self.assertIn("content/principles/README.md", paths)
        self.assertIn("content/skills/README.MD", paths)
        self.assertIn("content/principles/principle-leak/SKILL.md", paths)

    def test_flags_extended_secret_patterns(self):
        samples = {
            "principle-pem": "-----BEGIN " + "RSA PRIVATE KEY-----\n",
            "principle-slack": "token=" + "xoxb-" + "1234567890-abcdef\n",
            "principle-google": "key=" + "AIza" + "B" * 35 + "\n",
            "principle-ghpat": "pat=" + "github_pat_" + "x" * 24 + "\n",
        }
        for name, body in samples.items():
            d = self.root / f"content/principles/{name}"
            d.mkdir()
            (d / "SKILL.md").write_text(skill_md(name, "测试扩展密钥扫描覆盖场景。", body), encoding="utf-8")
        paths = {i.path for i in errors(self.root) if "密钥" in i.msg}
        for name in samples:
            self.assertIn(f"content/principles/{name}/SKILL.md", paths)

    def test_extended_secret_patterns_no_false_positives(self):
        safe_body = "\n".join([
            "AIzaShort",
            "xoxb-123",
            "github_pat_short",
            "-----BEGIN PUBLIC KEY-----",
            'password_env = "MY_PASS"',
        ])
        d = self.root / "content/principles/principle-safe"
        d.mkdir()
        (d / "SKILL.md").write_text(skill_md("principle-safe", "测试正常文本不会触发误报。", safe_body), encoding="utf-8")
        self.assertEqual(issues(self.root), [])

    def test_no_line_or_token_budget_errors_or_warnings(self):
        long_rule = "# Rule\n" + ("这是一段很长的中文规则内容。\n" * 80)
        long_skill = skill_md("spec", "当需要对齐需求并生成 Spec 时使用。", "这是一段很长的技能说明。\n" * 100)
        (self.root / "content/constitution/CONSTITUTION_L0.md").write_text(long_rule, encoding="utf-8")
        (self.root / "content/skills/spec/SKILL.md").write_text(long_skill, encoding="utf-8")
        self.assertEqual(issues(self.root), [])


if __name__ == "__main__":
    unittest.main()
