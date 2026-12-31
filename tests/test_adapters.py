import json
import os
import shutil
import subprocess
import unittest

from helpers import ROOT, make_tree

from packaging import builder, model

EXPECTED_CORE_SKILLS = {"spec", "verify", "ship", "init", "docs-maintain"}
EXPECTED_PRINCIPLE_SKILLS = {
    "principle-architecture-design",
    "principle-automation-ops",
    "principle-backend-api",
    "principle-debugging-evidence",
    "principle-frontend-ui",
    "principle-security",
    "principle-testing-ucase",
}
EXPECTED_ALL_SKILLS = EXPECTED_CORE_SKILLS | EXPECTED_PRINCIPLE_SKILLS


class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()
        self.out = self.root / "packaging/dist"
        builder.build_all(model.load(self.root), self.out, ["claude", "antigravity"])

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_claude_layout_principles_as_skills_and_no_auto_update_or_stop_hook(self):
        c = self.out / "claude"
        m = json.loads((c / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual((m["name"], m["version"]), ("ai314", "1.2.3"))
        hooks = json.loads((c / "hooks/hooks.json").read_text(encoding="utf-8"))
        self.assertIn("SessionStart", hooks["hooks"])
        self.assertNotIn("Stop", hooks["hooks"])
        self.assertFalse((c / "hooks/auto-update").exists())
        self.assertNotIn("auto-update", (c / "hooks/session-start").read_text(encoding="utf-8"))
        self.assertFalse((c / "principles").exists())
        self.assertTrue((c / "skills/principle-security/SKILL.md").is_file())
        rule = (c / "rules/AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/skills", rule)
        self.assertIn("`principle-security/SKILL.md`", rule)
        for name in ("init", "ship", "principle-security"):
            self.assertIn("disable-model-invocation: true", (c / f"skills/{name}/SKILL.md").read_text(encoding="utf-8"))
        for name in ("spec", "verify"):
            self.assertNotIn("disable-model-invocation", (c / f"skills/{name}/SKILL.md").read_text(encoding="utf-8"))

    def test_agy_layout_principles_as_skills_and_zero_hooks(self):
        a = self.out / "antigravity"
        m = json.loads((a / ".antigravity-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual((m["name"], m["version"], m["displayName"]), ("ai314", "1.2.3", "AI314"))
        self.assertFalse((a / "hooks").exists())
        self.assertFalse((a / "hooks.json").exists())
        self.assertFalse((a / ".gitignore").exists())
        self.assertFalse((a / "principles").exists())
        self.assertTrue((a / "skills/principle-security/SKILL.md").is_file())
        rule = (a / "rules/AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("$HOME/.gemini/config/plugins/ai314/skills", rule)
        self.assertIn("`principle-security/SKILL.md`", rule)
        for name in ("init", "ship", "principle-security"):
            self.assertNotIn("disable-model-invocation", (a / f"skills/{name}/SKILL.md").read_text(encoding="utf-8"))

    def test_session_start_escapes_and_expands_plugin_root(self):
        c = self.out / "claude"
        env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(c))
        r = subprocess.run([str(c / "hooks/session-start")], env=env, capture_output=True, text=True, check=True)
        data = json.loads(r.stdout)
        ctx = data["hookSpecificOutput"]["additionalContext"]
        self.assertIn("> AI314 宪法版本：v1.2.3", ctx)
        self.assertIn('"引号"', ctx)
        self.assertIn("\\反斜杠\\", ctx)
        self.assertIn(f"{c}/skills", ctx)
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
        self.assertEqual({p.name for p in proj.core_skills}, EXPECTED_CORE_SKILLS)
        self.assertEqual({p.name for p in proj.principles}, EXPECTED_PRINCIPLE_SKILLS)
        self.assertFalse((out / ".gitignore").exists())

        for plat in ("claude", "antigravity"):
            base = out / plat
            skills = {p.name for p in (base / "skills").iterdir() if p.is_dir()}
            self.assertEqual(skills, EXPECTED_ALL_SKILLS, plat)
            self.assertFalse((base / "principles").exists(), plat)
            self.assertFalse((base / "hooks/auto-update").exists())
            self.assertFalse(list(base.rglob("companion.py")))
            self.assertFalse(list(base.rglob("stacks")))

        self.assertFalse((out / "antigravity/hooks").exists())
        self.assertFalse((out / "antigravity/hooks.json").exists())

        for name in ("ship", "init", "docs-maintain", *sorted(EXPECTED_PRINCIPLE_SKILLS)):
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
