import json
import os
import shutil
import subprocess
import unittest

from helpers import ROOT, make_tree

from packaging import builder, model

EXPECTED_SKILLS = {"spec", "verify", "ship", "init", "docs-maintain"}


class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()
        self.out = self.root / "packaging/dist"
        builder.build_all(model.load(self.root), self.out, ["claude", "antigravity"])

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_claude_layout_principles_and_no_auto_update_or_stop_hook(self):
        c = self.out / "claude"
        m = json.loads((c / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual((m["name"], m["version"]), ("ai314", "1.2.3"))
        hooks = json.loads((c / "hooks/hooks.json").read_text(encoding="utf-8"))
        self.assertIn("SessionStart", hooks["hooks"])
        self.assertNotIn("Stop", hooks["hooks"])
        self.assertFalse((c / "hooks/auto-update").exists())
        self.assertNotIn("auto-update", (c / "hooks/session-start").read_text(encoding="utf-8"))
        self.assertFalse((c / "hooks/lessons").exists())
        self.assertFalse((c / "hooks/ai314-lessons").exists())
        self.assertFalse((c / "hooks/config.example.toml").exists())
        self.assertTrue((c / "principles/security.md").is_file())
        rule = (c / "rules/AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/principles", rule)
        self.assertIn("`security.md`", rule)
        self.assertIn("disable-model-invocation: true", (c / "skills/init/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("disable-model-invocation: true", (c / "skills/ship/SKILL.md").read_text(encoding="utf-8"))
        self.assertNotIn("disable-model-invocation", (c / "skills/spec/SKILL.md").read_text(encoding="utf-8"))
        self.assertNotIn("disable-model-invocation", (c / "skills/verify/SKILL.md").read_text(encoding="utf-8"))

    def test_agy_layout_principles_and_zero_hooks(self):
        a = self.out / "antigravity"
        m = json.loads((a / ".antigravity-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual((m["name"], m["version"], m["displayName"]), ("ai314", "1.2.3", "AI314"))
        self.assertFalse((a / "hooks").exists())
        self.assertFalse((a / "hooks.json").exists())
        self.assertFalse((a / ".gitignore").exists())
        self.assertTrue((a / "principles/security.md").is_file())
        rule = (a / "rules/AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("$HOME/.gemini/config/plugins/ai314/principles", rule)
        self.assertIn("`security.md`", rule)
        self.assertNotIn("disable-model-invocation", (a / "skills/init/SKILL.md").read_text(encoding="utf-8"))
        self.assertNotIn("disable-model-invocation", (a / "skills/ship/SKILL.md").read_text(encoding="utf-8"))

    def test_session_start_escapes_and_expands_plugin_root(self):
        c = self.out / "claude"
        env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(c))
        r = subprocess.run([str(c / "hooks/session-start")], env=env, capture_output=True, text=True, check=True)
        data = json.loads(r.stdout)
        ctx = data["hookSpecificOutput"]["additionalContext"]
        self.assertIn("> AI314 宪法版本：v1.2.3", ctx)
        self.assertIn('"引号"', ctx)
        self.assertIn("\\反斜杠\\", ctx)
        self.assertIn(f"{c}/principles", ctx)
        self.assertNotIn("${CLAUDE_PLUGIN_ROOT}", ctx)

    def test_session_start_missing_rule_is_silent(self):
        c = self.out / "claude"
        (c / "rules/AGENTS.md").unlink()
        env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(c))
        r = subprocess.run([str(c / "hooks/session-start")], env=env, capture_output=True, text=True, check=True)
        data = json.loads(r.stdout)
        self.assertEqual(data["hookSpecificOutput"]["additionalContext"], "")

    def test_real_repo_dist_assertions(self):
        out = self.root / "real-dist"
        proj = model.load(ROOT)
        builder.build_all(proj, out, ["claude", "antigravity"])
        expected_principles = {p.src_path.name for p in proj.principles}
        self.assertEqual(expected_principles, {"frontend-ui.md", "backend-api.md", "security.md", "testing-ucase.md"})
        self.assertFalse((out / ".gitignore").exists())

        for plat in ("claude", "antigravity"):
            base = out / plat
            skills = {p.name for p in (base / "skills").iterdir() if p.is_dir()}
            self.assertEqual(skills, EXPECTED_SKILLS, plat)
            principles = {p.name for p in (base / "principles").iterdir() if p.is_file()}
            self.assertEqual(principles, expected_principles, plat)
            self.assertFalse((base / "hooks/auto-update").exists())
            self.assertFalse((base / "hooks/lessons").exists())
            self.assertFalse((base / "hooks/ai314-lessons").exists())
            self.assertFalse((base / "hooks/config.example.toml").exists())
            self.assertFalse(list(base.rglob("companion.py")))
            self.assertFalse(list(base.rglob("stacks")))

        self.assertFalse((out / "antigravity/hooks").exists())
        self.assertFalse((out / "antigravity/hooks.json").exists())

        for name in ("ship", "init", "docs-maintain"):
            self.assertIn(
                "disable-model-invocation: true",
                (out / f"claude/skills/{name}/SKILL.md").read_text(encoding="utf-8"),
            )
            self.assertNotIn(
                "disable-model-invocation",
                (out / f"antigravity/skills/{name}/SKILL.md").read_text(encoding="utf-8"),
            )
        for name in ("spec", "verify"):
            self.assertNotIn(
                "disable-model-invocation",
                (out / f"claude/skills/{name}/SKILL.md").read_text(encoding="utf-8"),
            )


if __name__ == "__main__":
    unittest.main()
