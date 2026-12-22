import shutil
import unittest

from helpers import blueprint_md, make_tree, skill_md

from ai314build import model, validate


def errors(root):
    return [i for i in validate.validate(model.load(root)) if i.level == "error"]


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


if __name__ == "__main__":
    unittest.main()
