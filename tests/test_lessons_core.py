"""lessons 捕获链路：transcript 归一化、信号抽取、inbox、capture 命令。"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401  注入 sys.path

from lessons import cli, hookio, inbox, signals, transcript

FIX = Path(__file__).resolve().parent / "fixtures/lessons"
ENTRY = helpers.ROOT / "platforms/_common/ai314-lessons"


class TranscriptTest(unittest.TestCase):
    def test_claude_events(self):
        ev, off = transcript.read("claude", FIX / "claude.jsonl", 0)
        self.assertEqual(off, (FIX / "claude.jsonl").stat().st_size)
        users = [e.text for e in ev if e.role == "user"]
        self.assertEqual(users, ["帮我在 app.py 加一个 add 函数，不要改别的文件", "不对，不要放宽规则，应该修代码", "ok"])
        calls = [(e.tool, e.cmd, e.path) for e in ev if e.role == "call"]
        self.assertEqual(calls[0], ("Edit", "", "/p/app.py"))
        self.assertEqual(calls[1], ("Bash", "python -m pytest -q", ""))
        results = [(e.cmd, e.error) for e in ev if e.role == "result"]
        self.assertEqual(results[1], ("python -m pytest -q", True))
        self.assertEqual(results[4], ("", False))

    def test_agy_events(self):
        ev, _ = transcript.read("antigravity", FIX / "agy.jsonl", 0)
        users = [e.text for e in ev if e.role == "user"]
        self.assertEqual(users, ["帮我在 app.py 加一个 add 函数", "错了，应该修代码而不是放宽规则", "好的"])
        calls = [(e.tool, e.cmd, e.path) for e in ev if e.role == "call"]
        self.assertEqual(calls[1], ("run_command", "go test ./...", ""))
        self.assertEqual(calls[4], ("write_file", "", "/p/app.py"))
        results = [(e.cmd, e.error) for e in ev if e.role == "result"]
        self.assertEqual(results[1:5], [("go test ./...", True), ("make lint", True), ("make lint", True),
                                        ("", False)])

    def test_partial_last_line(self):
        d = Path(tempfile.mkdtemp())
        p = d / "t.jsonl"
        full = (FIX / "claude.jsonl").read_text(encoding="utf-8")
        p.write_text(full + '{"type":"user","message":{"role":"user","con', encoding="utf-8")
        ev, off = transcript.read("claude", p, 0)
        self.assertEqual(off, len(full.encode("utf-8")))
        ev2, off2 = transcript.read("claude", p, off)
        self.assertEqual((ev2, off2), ([], off))
        shutil.rmtree(d)

    def test_bad_line_skipped(self):
        d = Path(tempfile.mkdtemp())
        p = d / "t.jsonl"
        p.write_text("not json\n" + (FIX / "claude.jsonl").read_text(encoding="utf-8"), encoding="utf-8")
        ev, _ = transcript.read("claude", p, 0)
        self.assertEqual(len([e for e in ev if e.role == "user"]), 3)
        shutil.rmtree(d)


class SignalsTest(unittest.TestCase):
    def run_fix(self, plat, name):
        ev, _ = transcript.read(plat, FIX / name, 0)
        return signals.extract(ev, {})

    def test_signal_kinds(self):
        for plat, name in (("claude", "claude.jsonl"), ("antigravity", "agy.jsonl")):
            kinds = {s["kind"] for s in self.run_fix(plat, name)}
            self.assertEqual(kinds, {"correction", "ok", "test_flip", "tool_fail", "rework"}, plat)

    def test_first_message_not_correction(self):
        sigs = self.run_fix("claude", "claude.jsonl")
        corr = [s for s in sigs if s["kind"] == "correction"]
        self.assertEqual(len(corr), 1)
        self.assertEqual(corr[0]["user"], "不对，不要放宽规则，应该修代码")
        self.assertIn("要不要我把 lint 规则放宽", corr[0]["prev"])
        self.assertIn("Bash make lint", corr[0]["prev"])

    def test_ok_only_short(self):
        ev = [transcript.Event("user", "先做别的"), transcript.Event("assistant", "继续吗？"),
              transcript.Event("user", "ok 但是把 X 改成 Y")]
        self.assertEqual([s["kind"] for s in signals.extract(ev, {})], [])

    def test_ok_records_question(self):
        ok = [s for s in self.run_fix("claude", "claude.jsonl") if s["kind"] == "ok"]
        self.assertEqual(ok[0]["prev"], "另外是否同时更新 README？")

    def test_flip_and_fail_details(self):
        sigs = {s["kind"]: s for s in self.run_fix("antigravity", "agy.jsonl")}
        self.assertEqual(sigs["test_flip"]["cmd"], "go test ./...")
        self.assertIn("FAIL: TestAdd", sigs["test_flip"]["tail"])
        self.assertEqual(sigs["tool_fail"]["cmd"], "make lint")
        self.assertEqual(sigs["rework"]["files"], ["/p/app.py"])

    def test_state_carries_across_turns(self):
        # 真机 Stop hook 每轮增量读取：按用户消息切片，sess 经 JSON 往返模拟 state.json 持久化
        for plat, name in (("claude", "claude.jsonl"), ("antigravity", "agy.jsonl")):
            ev, _ = transcript.read(plat, FIX / name, 0)
            idx = [i for i, e in enumerate(ev) if e.role == "user"] + [len(ev)]
            sess, sigs = {}, []
            for a, b in zip([0] + idx[1:-1], idx[1:]):
                sigs += signals.extract(ev[a:b], sess)
                sess = json.loads(json.dumps(sess))
            by_kind = {s["kind"]: s for s in sigs}
            self.assertEqual(set(by_kind), {"correction", "ok", "test_flip", "tool_fail", "rework"}, plat)
            self.assertIn("lint 规则放宽", by_kind["correction"]["prev"], plat)
            self.assertIn("make lint", by_kind["correction"]["prev"], plat)
            self.assertIn("README", by_kind["ok"]["prev"], plat)
            self.assertEqual(len([s for s in sigs if s["kind"] == "rework"]), 1, plat)


class HookIoTest(unittest.TestCase):
    def test_parse_both(self):
        c = hookio.parse("claude", json.dumps({"transcript_path": "/t.jsonl", "cwd": "/w", "session_id": "s"}))
        self.assertEqual((str(c.transcript), c.cwd, c.session, c.workspaces), ("/t.jsonl", "/w", "s", ()))
        a = hookio.parse("antigravity", json.dumps({"transcriptPath": "/a.jsonl", "workspacePaths": ["/w2"],
                                                    "conversationId": "c"}))
        self.assertEqual((str(a.transcript), a.cwd, a.session, a.workspaces), ("/a.jsonl", "/w2", "c", ("/w2",)))
        m = hookio.parse("antigravity", json.dumps({
            "transcriptPath": "/m.jsonl",
            "workspacePaths": ["", "   ", 123, " /ws/a ", "/ws/b"],
            "cwd": "/fallback",
            "conversationId": "c2",
        }))
        self.assertEqual(m.workspaces, ("/ws/a", "/ws/b"))
        self.assertEqual(m.cwd, "/ws/a")
        self.assertIsNone(hookio.parse("claude", "garbage"))


def git_project() -> Path:
    d = Path(tempfile.mkdtemp(prefix="ai314-proj-"))
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    return d


class CaptureTest(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="ai314-home-"))
        self.proj = git_project()
        self.env = {"AI314_HOME": str(self.home), "HOME": str(self.home), "PATH": os.environ["PATH"]}
        self.tr = self.home / "t.jsonl"
        shutil.copy(FIX / "claude.jsonl", self.tr)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.proj, ignore_errors=True)

    def payload(self, cwd=None):
        return json.dumps({"transcript_path": str(self.tr), "cwd": str(cwd or self.proj), "session_id": "s1"})

    def capture(self, env=None, cwd=None):
        return cli.capture("claude", self.payload(cwd), env or self.env, foreground=True)

    def test_capture_writes_inbox(self):
        self.assertEqual(self.capture(), 0)
        items = inbox.Project(self.proj.resolve()).items()
        self.assertEqual(len(items), 5)
        self.assertEqual({i["session"] for i in items}, {"s1"})
        self.assertEqual(items[0]["platform"], "claude")
        self.assertIn("ts", items[0])
        self.assertEqual((self.proj / ".ai314/.gitignore").read_text(), "*\n")

    def test_capture_incremental(self):
        self.capture()
        self.capture()
        self.assertEqual(len(inbox.Project(self.proj.resolve()).items()), 5)

    def test_capture_non_git_uses_cwd(self):
        d = Path(tempfile.mkdtemp())
        self.assertEqual(self.capture(cwd=d), 0)
        self.assertEqual(len(inbox.Project(d).items()), 5)
        shutil.rmtree(d)

    def test_capture_skips_home(self):
        self.assertEqual(self.capture(cwd=self.home), 0)
        self.assertFalse((self.home / ".ai314").exists())

    def test_missing_transcript(self):
        self.tr.unlink()
        self.assertEqual(self.capture(), 0)
        self.assertEqual(inbox.Project(self.proj.resolve()).items(), [])

    def test_headless_noop(self):
        self.capture(env=dict(self.env, AI314_HEADLESS="1"))
        self.assertFalse((self.proj / ".ai314").exists())

    def test_disabled_and_off(self):
        self.capture(env=dict(self.env, AI314_LESSONS="off"))
        self.assertFalse((self.proj / ".ai314").exists())
        (self.proj / ".ai314").mkdir()
        (self.proj / ".ai314/disabled").touch()
        self.capture()
        self.assertEqual(inbox.Project(self.proj.resolve()).items(), [])

    def test_lock_prevents_double(self):
        p = inbox.Project(self.proj.resolve())
        p.ensure()
        with p.lock() as got:
            self.assertTrue(got)
            self.capture()
        self.assertEqual(p.items(), [])

    def test_lock_owner_only_unlinks_own(self):
        p = inbox.Project(self.proj.resolve())
        p.ensure()
        lockf = p.dir / "lock"
        with p.lock() as got:
            self.assertTrue(got)
            lockf.write_text("999999999")  # 模拟被他人接管
        self.assertTrue(lockf.exists())
        with p.lock() as got:  # 持有者进程已不存在：视为残留并接管
            self.assertTrue(got)
        self.assertFalse(lockf.exists())

    def test_busy_lock_defers_transcript(self):
        p = inbox.Project(self.proj.resolve())
        p.ensure()
        with p.lock():
            self.capture()
        self.assertEqual(p.items(), [])
        other = self.home / "t2.jsonl"
        shutil.copy(FIX / "claude.jsonl", other)
        # 被推迟的会话可能不会再有 Stop：由下一个拿到锁的（另一会话的）capture 补处理
        cli.capture("claude", json.dumps({"transcript_path": str(other), "cwd": str(self.proj),
                                          "session_id": "s2"}), self.env, foreground=True)
        self.assertEqual(len(p.items()), 10)
        self.assertEqual({i["session"] for i in p.items()}, {"s1", "s2"})
        self.assertEqual(p.state()["offsets"][str(self.tr)], self.tr.stat().st_size)

    def test_offsets_pruned_with_sessions(self):
        for i in range(25):
            t = self.home / f"s{i}.jsonl"
            shutil.copy(FIX / "claude.jsonl", t)
            cli.capture("claude", json.dumps({"transcript_path": str(t), "cwd": str(self.proj),
                                              "session_id": f"s{i}"}), self.env, foreground=True)
        st = inbox.Project(self.proj.resolve()).state()
        self.assertEqual(len(st["sessions"]), 20)
        self.assertEqual(len(st["offsets"]), 20)

    def test_entry_guard_old_python(self):
        stub = self.home / "py39"
        stub.write_text("#!/bin/sh\nexit 1\n")
        stub.chmod(0o755)
        r = subprocess.run([str(ENTRY), "status"], env=dict(self.env, AI314_PYTHON=str(stub)),
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_entry_script_runs(self):
        r = subprocess.run([str(ENTRY), "status"], cwd=self.proj, env=self.env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("runner", r.stdout)

    def _make_multi_repo_ws(self):
        ws = Path(tempfile.mkdtemp(prefix="ai314-multi-")).resolve()
        self.addCleanup(shutil.rmtree, ws, True)
        p1 = ws / "proj1"
        p2 = ws / "proj2"
        subprocess.run(["git", "init", "-q", str(p1)], check=True)
        subprocess.run(["git", "init", "-q", str(p2)], check=True)
        return ws, p1, p2

    def _write_claude_edit_tr(self, path: Path, edits: list[str], extra_lines: list[dict] | None = None):
        rows = [
            {"type": "user", "message": {"role": "user", "content": "请修改文件"}},
            {"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": f"u{i}", "name": "Edit", "input": {"file_path": f}}
                for i, f in enumerate(edits)
            ]}},
            {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "继续吗？"}]}},
            {"type": "user", "message": {"role": "user", "content": "ok"}},
        ]
        if extra_lines:
            rows.extend(extra_lines)
        path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")

    def test_multi_repo_capture_routes_to_edited_subrepo(self):
        ws, p1, p2 = self._make_multi_repo_ws()
        tr = self.home / "multi.jsonl"
        self._write_claude_edit_tr(tr, [str(p1 / "a.py")])
        payload = json.dumps({"transcript_path": str(tr), "cwd": str(ws), "session_id": "ms1"})
        self.assertEqual(cli.capture("claude", payload, self.env, foreground=True), 0)
        self.assertFalse((ws / ".ai314").exists())
        self.assertEqual(len(inbox.Project(p1).items()), 1)
        self.assertEqual(inbox.Project(p2).items(), [])

    def test_multi_repo_capture_qa_only_skips_and_logs(self):
        ws, p1, p2 = self._make_multi_repo_ws()
        tr = self.home / "qa.jsonl"
        tr.write_text(
            json.dumps({"type": "user", "message": {"role": "user", "content": "介绍一下项目"}}) + "\n"
            + json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "好的。"}]}}) + "\n",
            encoding="utf-8",
        )
        payload = json.dumps({"transcript_path": str(tr), "cwd": str(ws), "session_id": "ms-qa"})
        self.assertEqual(cli.capture("claude", payload, self.env, foreground=True), 0)
        self.assertFalse((ws / ".ai314").exists())
        self.assertFalse((p1 / ".ai314").exists())
        self.assertFalse((p2 / ".ai314").exists())
        log = (self.home / "data/logs/lessons.log").read_text(encoding="utf-8")
        self.assertIn("multi-repo ambiguous", log)

    def test_multi_repo_capture_sticky_preferred_and_no_dup(self):
        ws, p1, p2 = self._make_multi_repo_ws()
        tr = self.home / "sticky.jsonl"
        self._write_claude_edit_tr(tr, [str(p1 / "a.py")])
        payload = json.dumps({"transcript_path": str(tr), "cwd": str(ws), "session_id": "ms-sticky"})
        cli.capture("claude", payload, self.env, foreground=True)
        self.assertEqual(len(inbox.Project(p1).items()), 1)
        # 第 2 轮在 proj2 编辑 2 次，因 proj1 已有 preferred 会话记录，仍归属 proj1 且不重复采集
        with tr.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "b1", "name": "Edit", "input": {"file_path": str(p2 / "1.py")}},
                {"type": "tool_use", "id": "b2", "name": "Edit", "input": {"file_path": str(p2 / "2.py")}},
            ]}}) + "\n")
            f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "不对，再改"}}) + "\n")
        cli.capture("claude", payload, self.env, foreground=True)
        self.assertEqual(len(inbox.Project(p1).items()), 2)
        self.assertFalse((p2 / ".ai314").exists())
        self.assertFalse((ws / ".ai314").exists())

    def test_multi_repo_capture_preferred_disabled_skips(self):
        ws, p1, p2 = self._make_multi_repo_ws()
        tr = self.home / "dis.jsonl"
        self._write_claude_edit_tr(tr, [str(p1 / "a.py")])
        payload = json.dumps({"transcript_path": str(tr), "cwd": str(ws), "session_id": "ms-dis"})
        cli.capture("claude", payload, self.env, foreground=True)
        self.assertEqual(len(inbox.Project(p1).items()), 1)
        (p1 / ".ai314/disabled").touch()
        with tr.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "b1", "name": "Edit", "input": {"file_path": str(p2 / "1.py")}},
                {"type": "tool_use", "id": "b2", "name": "Edit", "input": {"file_path": str(p2 / "2.py")}},
            ]}}) + "\n")
            f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "不对，改错了"}}) + "\n")
        cli.capture("claude", payload, self.env, foreground=True)
        self.assertEqual(len(inbox.Project(p1).items()), 1)
        self.assertFalse((p2 / ".ai314").exists())

    def test_agy_multi_workspace_paths_routing(self):
        ws, p1, p2 = self._make_multi_repo_ws()
        notes = ws / "notes"
        notes.mkdir()
        tr = self.home / "agy_multi.jsonl"
        tr.write_text(
            json.dumps({"type": "USER_INPUT", "content": "<USER_REQUEST>改文件</USER_REQUEST>"}) + "\n"
            + json.dumps({"type": "PLANNER_RESPONSE", "content": "继续吗？",
                          "tool_calls": [{"name": "edit_file", "args": {"Path": str(p2 / "main.go")}}]}) + "\n"
            + json.dumps({"type": "USER_INPUT", "content": "<USER_REQUEST>ok</USER_REQUEST>"}) + "\n",
            encoding="utf-8",
        )
        # 双 Git 仓按编辑路径归属 proj2
        raw = json.dumps({"transcriptPath": str(tr), "workspacePaths": [str(p1), str(p2)], "conversationId": "ag1"})
        self.assertEqual(cli.capture("antigravity", raw, self.env, foreground=True), 0)
        self.assertEqual(len(inbox.Project(p2).items()), 1)
        self.assertFalse((p1 / ".ai314").exists())
        # 非 Git + Git 仓混合过滤普通目录，唯一归属 proj1
        tr2 = self.home / "agy_mix.jsonl"
        tr2.write_text(
            json.dumps({"type": "USER_INPUT", "content": "<USER_REQUEST>问一下</USER_REQUEST>"}) + "\n"
            + json.dumps({"type": "PLANNER_RESPONSE", "content": "继续吗？"}) + "\n"
            + json.dumps({"type": "USER_INPUT", "content": "<USER_REQUEST>ok</USER_REQUEST>"}) + "\n",
            encoding="utf-8",
        )
        raw2 = json.dumps({"transcriptPath": str(tr2), "workspacePaths": [str(notes), str(p1)], "conversationId": "ag2"})
        self.assertEqual(cli.capture("antigravity", raw2, self.env, foreground=True), 0)
        self.assertEqual(len(inbox.Project(p1).items()), 1)
        self.assertFalse((notes / ".ai314").exists())

    def test_multi_repo_capture_background_exits_cleanly_when_ambiguous(self):
        ws, p1, p2 = self._make_multi_repo_ws()
        tr = self.home / "bg.jsonl"
        tr.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": "hello"}}) + "\n", encoding="utf-8")
        payload = json.dumps({"transcript_path": str(tr), "cwd": str(ws), "session_id": "ms-bg"})
        r = subprocess.run([str(ENTRY), "capture", "--platform", "claude"], input=payload,
                           env=self.env, capture_output=True, text=True, timeout=5)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((ws / ".ai314").exists())
        self.assertFalse((p1 / ".ai314").exists())
        self.assertFalse((p2 / ".ai314").exists())


if __name__ == "__main__":
    unittest.main()
