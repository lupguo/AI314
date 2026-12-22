import json
import os
import shutil
import subprocess
import unittest

from helpers import make_tree

from ai314build import build, model


class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()
        self.out = self.root / "dist"
        build.build_all(model.load(self.root), self.out, ["claude", "antigravity"])

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_claude_layout_and_manual_only_frontmatter(self):
        c = self.out / "claude"
        m = json.loads((c / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(m["name"], "ai314")
        self.assertEqual(m["version"], "1.2.3")
        self.assertEqual(m["author"], {"name": "tester"})
        hooks = json.loads((c / "hooks/hooks.json").read_text())
        cmd = hooks["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/hooks/session-start", cmd)
        self.assertTrue(os.access(c / "hooks/session-start", os.X_OK))
        self.assertIn("> AI314 宪法版本：v1.2.3", (c / "rules/AGENTS.md").read_text())
        init_md = (c / "skills/init/SKILL.md").read_text(encoding="utf-8")
        spec_md = (c / "skills/spec/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("disable-model-invocation: true", init_md)
        self.assertNotIn("disable-model-invocation", spec_md)
        self.assertTrue((c / "skills/init/stacks/go-microservice/BLUEPRINT.md").is_file())
        self.assertTrue((c / "skills/init/stacks/go-microservice/Makefile.tpl").is_file())

    def test_marketplace_points_to_claude(self):
        mp = json.loads((self.out / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual(mp["name"], "ai314")
        self.assertEqual(mp["plugins"][0]["name"], "ai314")
        self.assertEqual(mp["plugins"][0]["source"], "./claude")

    def test_agy_layout_without_disable_model_invocation(self):
        a = self.out / "antigravity"
        m = json.loads((a / ".antigravity-plugin/plugin.json").read_text())
        self.assertEqual((m["name"], m["version"]), ("ai314", "1.2.3"))
        self.assertEqual(m["displayName"], "AI314")
        rule = (a / "rules/AGENTS.md").read_text()
        self.assertIn("> AI314 宪法版本：v1.2.3", rule)
        self.assertNotIn("disable-model-invocation", (a / "skills/init/SKILL.md").read_text(encoding="utf-8"))
        self.assertNotIn("disable-model-invocation", (a / "skills/spec/SKILL.md").read_text(encoding="utf-8"))
        self.assertTrue((a / "skills/init/stacks/go-microservice/BLUEPRINT.md").is_file())
        self.assertTrue((a / "skills/init/stacks/go-microservice/Makefile.tpl").is_file())
        hooks = json.loads((a / "hooks.json").read_text())
        self.assertIn("/plugins/ai314/hooks/auto-update", hooks["ai314"]["SessionStart"][0]["command"])
        self.assertTrue(os.access(a / "hooks/auto-update", os.X_OK))

    def test_claude_stop_hook(self):
        c = self.out / "claude"
        hooks = json.loads((c / "hooks/hooks.json").read_text())
        cmd = hooks["hooks"]["Stop"][0]["hooks"][0]["command"]
        self.assertIn('ai314-lessons" capture --platform claude', cmd)
        self.assertTrue(os.access(c / "hooks/ai314-lessons", os.X_OK))
        self.assertTrue((c / "hooks/lessons/cli.py").is_file())
        self.assertTrue((c / "hooks/config.example.toml").is_file())
        self.assertFalse((c / "hooks/lessons/__pycache__").exists())

    def test_agy_stop_hook(self):
        a = self.out / "antigravity"
        stop = json.loads((a / "hooks.json").read_text())["ai314"]["Stop"][0]
        self.assertIn("/plugins/ai314/hooks/ai314-lessons", stop["command"])
        self.assertIn("capture --platform antigravity", stop["command"])
        self.assertTrue(stop["command"].endswith("echo '{}'"))
        self.assertEqual(stop["timeout"], 5)
        self.assertTrue(os.access(a / "hooks/ai314-lessons", os.X_OK))
        self.assertTrue((a / "hooks/lessons/runner.py").is_file())

    def test_dist_gitignore(self):
        self.assertEqual((self.out / ".gitignore").read_text(), "config.toml\ndata/\n")

    def test_session_start_json_escaping(self):
        c = self.out / "claude"
        env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(c))
        r = subprocess.run([str(c / "hooks/session-start")], env=env, capture_output=True, text=True, check=True)
        data = json.loads(r.stdout)
        ctx = data["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(data["hookSpecificOutput"]["hookEventName"], "SessionStart")
        self.assertIn("> AI314 宪法版本：v1.2.3", ctx)
        self.assertIn('"引号"', ctx)
        self.assertIn("\\反斜杠\\", ctx)

    def test_session_start_missing_rule_is_silent(self):
        c = self.out / "claude"
        (c / "rules/AGENTS.md").unlink()
        env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(c))
        r = subprocess.run([str(c / "hooks/session-start")], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(json.loads(r.stdout or "{}").get("hookSpecificOutput", {}).get("additionalContext", ""), "")


if __name__ == "__main__":
    unittest.main()
