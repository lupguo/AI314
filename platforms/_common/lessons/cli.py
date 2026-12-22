"""命令入口：capture（Stop hook）| digest | clear | stats | distill | contribute | status | doctor。"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

from . import backoff, config, distill, hookio, inbox, paths, runner, signals, transcript

MAX_SESSIONS = 20


def _capture_locked(proj: inbox.Project, hi: hookio.HookInput, platform: str) -> None:
    st = proj.state()
    offsets = st.setdefault("offsets", {})
    key = str(hi.transcript)
    events, end = transcript.read(platform, hi.transcript, offsets.get(key, 0))
    sessions = st.setdefault("sessions", {})
    sess = sessions.pop(hi.session, {})
    sessions[hi.session] = sess  # 移到末尾：按最近活跃淘汰
    sess["transcript"] = key
    extracted = signals.extract(events, sess)
    proj.append(extracted, {"platform": platform, "session": hi.session})
    kinds = [it.get("kind", "") for it in extracted if it.get("kind")]
    if kinds or not sess.get("metrics_seen"):
        proj.record_metrics(hi.session, platform, kinds)
        sess["metrics_seen"] = True
    offsets[key] = end
    for old in list(sessions)[:-MAX_SESSIONS]:
        sessions.pop(old, None)
    live = {s.get("transcript") for s in sessions.values()}
    st["offsets"] = {k: v for k, v in offsets.items() if k in live}
    proj.save_state(st)


def _capture_work(proj, hi, platform, cfg, env) -> None:
    with proj.lock() as got:
        if not got:
            proj.defer({"platform": platform, "transcript": str(hi.transcript), "session": hi.session,
                        "cwd": hi.cwd})
            return
        proj.ensure()
        _capture_locked(proj, hi, platform)
        for d in proj.take_deferred():
            _capture_locked(proj, hookio.HookInput(Path(d["transcript"]), d.get("cwd", ""), d["session"]),
                            d.get("platform", platform))
        distilled = cfg.lessons["mode"] != "capture-only" and distill.maybe_run(proj, cfg, env)
    if distilled:
        # 回流可能耗时数十分钟：释放项目锁后再做，避免阻塞后续 capture
        from . import contribute
        contribute.maybe_run(cfg, env)


def _detach() -> bool:
    """fork 到后台：父进程立即返回，hook 不阻塞会话；子进程脱离 hook 的 stdio。"""
    if os.fork() > 0:
        return False
    os.setsid()
    devnull = os.open(os.devnull, os.O_RDWR)
    for fd in (0, 1, 2):
        os.dup2(devnull, fd)
    return True


def _resolve_multi_repo_target(
    platform: str, hi: hookio.HookInput, candidates: list[Path], env
) -> Path | None:
    events, _ = transcript.read(platform, hi.transcript, 0)
    edit_paths = [e.path for e in events if e.role == "call" and e.path]
    base_dir = Path(hi.cwd).resolve() if hi.cwd and Path(hi.cwd).is_dir() else None
    preferred = {
        c.resolve()
        for c in candidates
        if hi.session in (inbox.Project(c).state().get("sessions") or {})
    }
    matched = {
        m for fp in edit_paths if (m := paths.match_repo(fp, candidates, base_dir=base_dir)) is not None
    }
    target = paths.infer_project_from_paths(edit_paths, candidates, base_dir=base_dir, preferred=preferred)
    if target is None:
        paths.log(
            f"[capture] multi-repo ambiguous for session={hi.session} cwd={hi.cwd} candidates={len(candidates)}",
            env,
        )
        return None
    if len(matched) >= 2:
        reason = "preferred" if target in preferred else "by-edit-count"
        paths.log(
            f"[capture] multi-repo cross-repo session={hi.session} target={target} reason={reason} matched={len(matched)}",
            env,
        )
    return target


def capture(platform: str, raw: str, env, foreground: bool = False) -> int:
    if env.get("AI314_HEADLESS") == "1":
        return 0
    cfg = config.load(env)
    hi = hookio.parse(platform, raw)
    if cfg.lessons["mode"] == "off" or hi is None:
        return 0
    root, candidates = paths.resolve_workspaces(hi.workspaces, hi.cwd, env)
    if root is None and not candidates:
        return 0
    if root is not None:
        proj = inbox.Project(root)
        if proj.disabled():
            return 0
        if not foreground and not _detach():
            return 0
        try:
            _capture_work(proj, hi, platform, cfg, env)
        except Exception as e:  # 后台失败只记日志，绝不影响会话
            paths.log(f"[capture] {type(e).__name__}: {e}", env)
        if not foreground:
            os._exit(0)
        return 0
    # 多仓工作区：先脱离热路径，再在后台依据 transcript 编辑路径归属目标子仓
    if not foreground and not _detach():
        return 0
    try:
        target = _resolve_multi_repo_target(platform, hi, candidates, env)
        if target is not None:
            proj = inbox.Project(target)
            if not proj.disabled():
                _capture_work(proj, hi, platform, cfg, env)
    except Exception as e:  # 后台失败只记日志，绝不影响会话
        paths.log(f"[capture] {type(e).__name__}: {e}", env)
    if not foreground:
        os._exit(0)
    return 0


def _mask(url: str) -> str:
    if not url:
        return "-"
    u = urlparse(url)
    return f"{u.hostname}:{u.port}" if u.port else (u.hostname or "?")


def status(env, cwd: str) -> int:
    cfg = config.load(env)
    print(f"home: {paths.home(env)}")
    print(f"mode: {cfg.lessons['mode']}  contribute: {cfg.lessons['contribute']}  "
          f"upstream: {cfg.lessons['upstream']}  src: {cfg.lessons['src']}")
    agent = cfg.agent_for("distill")
    try:
        name, b = runner.resolve(agent, env)
        print(f"runner: {name} ({b})  model: {agent.get('model') or '(default)'}")
    except runner.RunError:
        print(f"runner: not found ({agent.get('runner')})")
    print(f"proxy: https={_mask(cfg.network['https_proxy'])} http={_mask(cfg.network['http_proxy'])}")
    root, candidates = paths.resolve_project(cwd, env)
    if root:
        print(f"project: {root} ({paths.project_id(root)})  inbox: {len(inbox.Project(root).items())}")
    elif candidates:
        ws = Path(cwd).resolve()
        print(f"workspace (multi-repo): {ws}")
        for repo in candidates:
            print(f"  - {repo} ({paths.project_id(repo)})  inbox: {len(inbox.Project(repo).items())}")
        for rel in (".ai314", "docs/ai314"):
            legacy = ws / rel
            if legacy.exists():
                print(f"warning: legacy dir detected under multi-repo workspace: {legacy} (not auto-migrated)")
    else:
        print(f"project: none ({cwd})")
    print(f"backoff: {json.dumps(backoff.snapshot(env), ensure_ascii=False)}")
    pj = paths.data_dir(env) / "projects.json"
    if pj.is_file():
        for pid, info in json.loads(pj.read_text(encoding="utf-8")).items():
            print(f"  {pid} -> {info.get('path')}")
    for w in cfg.warnings:
        print(f"warning: {w}")
    return 0


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ai314-lessons")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture")
    c.add_argument("--platform", choices=["claude", "antigravity"], default="claude")
    c.add_argument("--foreground", action="store_true")
    d = sub.add_parser("distill")
    d.add_argument("--project", default=os.getcwd())
    dg = sub.add_parser("digest")
    dg.add_argument("--project", default=os.getcwd())
    dg.add_argument("--limit", type=int, default=50)
    dg.add_argument("--json", action="store_true")
    cl = sub.add_parser("clear")
    cl.add_argument("--project", default=os.getcwd())
    cl.add_argument("--count", type=int, default=None)
    st = sub.add_parser("stats")
    st.add_argument("--project", default=os.getcwd())
    st.add_argument("--days", type=int, default=None)
    st.add_argument("--json", action="store_true")
    sub.add_parser("contribute")
    sub.add_parser("status")
    sub.add_parser("doctor")
    return p


def main(argv: list[str], stdin=sys.stdin, env=os.environ) -> int:
    a = _parser().parse_args(argv)
    if a.cmd == "capture":
        return capture(a.platform, stdin.read(), env, a.foreground)
    if env.get("AI314_HEADLESS") == "1":
        return 0
    if a.cmd == "status":
        return status(env, os.getcwd())
    from . import commands  # 按需加载，capture 热路径保持轻量
    return commands.run(a, env)
