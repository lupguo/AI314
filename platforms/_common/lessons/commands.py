"""手动命令：digest | clear | stats | distill | contribute | doctor。"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from . import config, contribute, digest, distill, inbox, netcheck, paths, runner, stats

DOCTOR_PROMPT = 'Reply with exactly this JSON and nothing else: {"ok":1}'


def _require_project(project: str, env) -> Path | None:
    root, candidates = paths.resolve_project(project, env)
    if root is not None:
        return root
    if candidates:
        print(f"multi-repo workspace detected under {project}; specify --project <repo>:")
        for repo in candidates:
            print(f"  - {repo}")
        return None
    print(f"not a project dir: {project}")
    return None


def _digest(project: str, limit: int, as_json: bool, env) -> int:
    root = _require_project(project, env)
    if root is None:
        return 1
    data = digest.collect(inbox.Project(root), limit=limit)
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(digest.format_markdown(data), end="")
    return 0


def _clear(project: str, count: int | None, env) -> int:
    root = _require_project(project, env)
    if root is None:
        return 1
    try:
        removed = digest.clear_inbox(inbox.Project(root), count=count)
    except RuntimeError as e:
        print(str(e))
        return 1
    print(f"cleared {removed} inbox item(s)")
    return 0


def _stats(project: str, days: int | None, as_json: bool, env) -> int:
    root = _require_project(project, env)
    if root is None:
        return 1
    data = stats.collect(inbox.Project(root), days=days)
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(stats.format_markdown(data), end="")
    return 0


def _distill(project: str, env) -> int:
    root = _require_project(project, env)
    if root is None:
        return 1
    proj = inbox.Project(root)
    with proj.lock() as got:
        if not got:
            print("busy: another capture/distill is running")
            return 1
        if not proj.items():
            print("inbox empty")
            return 0
        ok = distill.run(proj, config.load(env), env)
    if ok:
        contribute.maybe_run(config.load(env), env)
    print("distill ok" if ok else f"distill failed, see {paths.data_dir(env) / 'logs/lessons.log'}")
    return 0 if ok else 1


def _contribute(env) -> int:
    contribute.maybe_run(config.load(env), env)
    print(f"done, see {paths.data_dir(env) / 'logs/lessons.log'}")
    return 0


def doctor(env, stage: str = "distill") -> int:
    cfg = config.load(env)
    for w in cfg.warnings:
        print(f"warning: {w}")
    try:
        name, b = runner.resolve(cfg.agent_for(stage), env)
    except runner.RunError as e:
        print(f"network: skipped\nrunner: fail no_runner ({e.detail})")
        return 1
    child = netcheck.child_env(cfg.network, env)
    url = cfg.network.get("probe_url") or runner.default_probe(name, child)
    if not netcheck.probe(url, child):
        print(f"network: fail ({url}，检查 [network] 代理配置)")
        return 1
    print(f"network: ok ({url})")
    try:
        with tempfile.TemporaryDirectory(prefix="ai314-doctor-") as tmp:
            out = runner.ask(DOCTOR_PROMPT, cfg, stage, env, Path(tmp))
    except runner.RunError as e:
        print(f"runner: fail {e.kind} ({name} {b}): {e.detail[:300]}")
        return 1
    if out != {"ok": 1}:
        print(f"runner: fail bad_output ({name}): {out}")
        return 1
    print(f"runner: ok ({name} {b}, model={cfg.agent_for(stage).get('model') or 'default'})")
    return 0


def run(args, env) -> int:
    if args.cmd == "digest":
        return _digest(args.project, args.limit, args.json, env)
    if args.cmd == "clear":
        return _clear(args.project, args.count, env)
    if args.cmd == "stats":
        return _stats(args.project, args.days, args.json, env)
    if args.cmd == "distill":
        return _distill(args.project, env)
    if args.cmd == "contribute":
        return _contribute(env)
    return doctor(env)
