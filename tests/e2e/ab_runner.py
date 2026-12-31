"""AI314 A/B 对照隔离运行器：产物导出、双端隔离执行、指标解析与盲态成对 Judge。"""
from __future__ import annotations

import io
import json
import os
import random
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable

from tests.e2e.ab_cases import CaseSpec, CheckResult, inspect_git_diff

RunCmd = Callable[[list[str], dict[str, str], int], subprocess.CompletedProcess[str]]
_FENCE_JSON_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)
_BRACE_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


@dataclass(frozen=True)
class ParsedAgentOutput:
    reply: str
    duration_ms: float
    num_turns: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    reply_chars: int
    model: str
    cost_usd: float
    exec_error: bool
    error_reason: str = ""


@dataclass(frozen=True)
class TrialResult:
    case_id: str
    tag: str
    polarity: str
    arm: str  # "baseline" | "candidate"
    run_index: int
    passed: bool
    exec_error: bool
    error_reason: str
    summary: str
    checks: dict[str, bool]
    diff_lines: int
    changed_files: list[str]
    diff_text: str
    reply: str
    duration_ms: float
    num_turns: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    reply_chars: int
    model: str
    cost_usd: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class JudgeVerdict:
    case_id: str
    run_index: int
    winner: str  # "candidate" | "baseline" | "tie" | "error"
    raw_winner: str
    reason: str
    x_is_candidate: bool
    duration_ms: float = 0.0
    model: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def platform_for_agent(agent: str) -> str:
    if agent == "tclaude":
        return "claude"
    if agent == "agy":
        return "antigravity"
    raise ValueError(f"不支持的 agent: {agent!r}")


def parse_env_overrides(env_str: str) -> dict[str, str]:
    env = dict(os.environ)
    if not env_str.strip():
        return env
    try:
        pairs = shlex.split(env_str)
    except ValueError as exc:
        raise ValueError(f"AGY_ENV 解析失败: {exc}") from exc
    for pair in pairs:
        if "=" not in pair:
            raise ValueError(f"AGY_ENV 项缺少 '=': {pair!r}")
        k, v = pair.split("=", 1)
        env[k] = v
    return env


def validate_git_ref(repo_root: Path, ref: str) -> str:
    if not ref or ref.startswith("-"):
        raise ValueError(f"非法 git ref: {ref!r}")
    proc = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=15,
    )
    if proc.returncode != 0:
        raise ValueError(f"无法解析 git ref '{ref}'（请确认提交/标签/分支存在）")
    return proc.stdout.strip()


def _safe_extract_tar(data: bytes, dest: Path) -> None:
    dest_resolved = dest.resolve()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as tf:
        for member in tf.getmembers():
            target = (dest / member.name).resolve()
            if target != dest_resolved and dest_resolved not in target.parents:
                raise RuntimeError(f"archive 含越界路径: {member.name}")
        tf.extractall(dest)


def _run_packaging_build(src_root: Path, out_dir: Path, platform: str) -> Path:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(src_root)
    proc = subprocess.run(
        [
            sys.executable, "-m", "packaging", "build",
            "--root", str(src_root),
            "--out", str(out_dir),
            "--platforms", platform,
        ],
        cwd=src_root,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=60,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(f"构建插件产物失败（root={src_root}, platform={platform}）: {detail}")
    plugin_dir = out_dir / platform
    if not plugin_dir.is_dir():
        raise RuntimeError(f"构建产物目录缺失: {plugin_dir}")
    return plugin_dir


def build_ref_artifact(repo_root: Path, ref: str, platform: str, tmp_root: Path) -> Path:
    """从指定 git ref 导出至临时目录并构建对应平台插件产物（零工作区污染）。"""
    commit_sha = validate_git_ref(repo_root, ref)
    archive = subprocess.run(
        ["git", "archive", "--format=tar", commit_sha],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=60,
    )
    if archive.returncode != 0:
        err = archive.stderr.decode("utf-8", "replace").strip()
        raise RuntimeError(f"git archive {ref} 失败: {err}")
    base_src = tmp_root / "base_src"
    base_dist = tmp_root / "base_dist"
    base_src.mkdir(parents=True, exist_ok=True)
    _safe_extract_tar(archive.stdout, base_src)
    return _run_packaging_build(base_src, base_dist, platform)


def build_workspace_artifact(repo_root: Path, platform: str, tmp_root: Path) -> Path:
    """从当前工作区构建对应平台插件产物至临时目录（不触碰仓库 packaging/dist/）。"""
    cand_dist = tmp_root / "cand_dist"
    return _run_packaging_build(repo_root, cand_dist, platform)


def build_agent_command(
    agent: str,
    bin_path: str,
    prompt: str,
    *,
    plugin_dir: Path | None = None,
    model: str | None = None,
    timeout: int = 180,
    judge_mode: bool = False,
) -> list[str]:
    if agent == "tclaude":
        cmd = [
            bin_path, "-p", prompt,
            "--output-format", "json",
            "--no-session-persistence",
            "--setting-sources", "",
            "--strict-mcp-config",
        ]
        if judge_mode:
            cmd.extend(["--tools", ""])
        else:
            cmd.extend([
                "--permission-mode", "acceptEdits",
                "--allowedTools", "Read,Edit,Write,Bash,Glob,Grep",
            ])
            if plugin_dir is not None:
                cmd.extend(["--plugin-dir", str(plugin_dir), "--add-dir", str(plugin_dir)])
        if model:
            cmd.extend(["--model", model])
        return cmd

    if agent == "agy":
        inner_timeout = max(timeout - 5, 1)
        cmd = [
            bin_path, "-p", prompt,
            "--output-format", "json",
            "--mode", "auto",
            "--dangerously-skip-permissions",
            "--print-timeout", f"{inner_timeout}s",
        ]
        if model:
            cmd.extend(["--model", model])
        return cmd

    raise ValueError(f"不支持的 agent: {agent!r}")


def _default_run_cmd(cmd: list[str], env: dict[str, str], timeout: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=timeout,
    )


class AgyPluginSession:
    """管理 agy 插件备份、切换与异常/信号安全恢复，确保运行前后零残留。"""

    def __init__(
        self,
        agy_bin: str = "agy",
        agy_env: str = "",
        plugin_name: str = "ai314",
        run_cmd: RunCmd | None = None,
        timeout: int = 60,
    ) -> None:
        self.agy_bin = agy_bin
        self.agy_env = agy_env
        self.plugin_name = plugin_name
        self._run_cmd: RunCmd = run_cmd or _default_run_cmd
        self.timeout = timeout
        self._env: dict[str, str] = {}
        self._orig_installed = False
        self._orig_enabled = True
        self._backup_root: Path | None = None
        self._backup_dir: Path | None = None
        self._restored = False
        self._prev_handlers: dict[int, Any] = {}

    def _exec(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        return self._run_cmd([self.agy_bin, *args], self._env, self.timeout)

    def __enter__(self) -> AgyPluginSession:
        self._env = parse_env_overrides(self.agy_env)
        proc = self._exec(["plugin", "list", "--json"])
        if proc.returncode != 0:
            raise RuntimeError(f"读取 agy 插件列表失败: {(proc.stderr or proc.stdout).strip()}")
        try:
            plugins = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"解析 agy plugin list --json 失败: {exc}") from exc
        if not isinstance(plugins, list):
            raise RuntimeError("agy plugin list --json 返回格式非列表")

        for item in plugins:
            if isinstance(item, dict) and item.get("name") == self.plugin_name:
                self._orig_installed = True
                self._orig_enabled = bool(item.get("enabled", True))
                raw_path = item.get("path")
                if raw_path and Path(raw_path).is_dir():
                    self._backup_root = Path(tempfile.mkdtemp(prefix=f"ai314-agy-bak-"))
                    self._backup_dir = self._backup_root / self.plugin_name
                    shutil.copytree(Path(raw_path), self._backup_dir)
                else:
                    raise RuntimeError(f"已安装的 {self.plugin_name} 插件路径不存在: {raw_path!r}")
                break

        self._install_signal_handlers()
        return self

    def _install_signal_handlers(self) -> None:
        if threading.current_thread() is not threading.main_thread():
            return
        for sig in (signal.SIGINT, signal.SIGTERM):
            prev = signal.getsignal(sig)
            self._prev_handlers[sig] = prev

            def _handler(signum: int, frame: Any, _sig: int = sig, _prev: Any = prev) -> None:
                self.restore()
                if callable(_prev):
                    _prev(signum, frame)
                elif _sig == signal.SIGINT:
                    raise KeyboardInterrupt
                else:
                    raise SystemExit(128 + signum)

            signal.signal(sig, _handler)

    def _restore_signal_handlers(self) -> None:
        for sig, prev in self._prev_handlers.items():
            signal.signal(sig, prev)
        self._prev_handlers.clear()

    def activate(self, plugin_dir: Path | None) -> None:
        self._exec(["plugin", "uninstall", self.plugin_name])
        if plugin_dir is not None:
            proc = self._exec(["plugin", "install", str(plugin_dir)])
            if proc.returncode != 0:
                raise RuntimeError(
                    f"安装 agy 插件失败 ({plugin_dir}): {(proc.stderr or proc.stdout).strip()}"
                )

    def restore(self) -> None:
        if self._restored:
            return
        self._restored = True
        restore_error: str | None = None
        try:
            self._exec(["plugin", "uninstall", self.plugin_name])
            if self._orig_installed and self._backup_dir is not None and self._backup_dir.is_dir():
                proc = self._exec(["plugin", "install", str(self._backup_dir)])
                if proc.returncode != 0:
                    restore_error = f"恢复 agy 原插件失败: {(proc.stderr or proc.stdout).strip()}"
                elif not self._orig_enabled:
                    dis = self._exec(["plugin", "disable", self.plugin_name])
                    if dis.returncode != 0:
                        restore_error = f"恢复 agy 插件 disabled 状态失败: {(dis.stderr or dis.stdout).strip()}"
        finally:
            if self._backup_root is not None:
                shutil.rmtree(self._backup_root, ignore_errors=True)
                self._backup_root = None
                self._backup_dir = None
            self._restore_signal_handlers()
        if restore_error:
            raise RuntimeError(restore_error)

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        try:
            self.restore()
        except Exception:
            if exc_type is None:
                raise


def _extract_json_object(text: str) -> dict[str, Any] | None:
    stripped = text.strip()
    if not stripped:
        return None
    try:
        obj = json.loads(stripped)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    for line in reversed(stripped.splitlines()):
        cand = line.strip()
        if cand.startswith("{") and cand.endswith("}"):
            try:
                obj = json.loads(cand)
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                continue
    return None


def parse_agent_output(
    agent: str,
    stdout: str,
    stderr: str,
    returncode: int,
    wall_ms: float,
) -> ParsedAgentOutput:
    """兼容 tclaude 与 agy 的 JSON 输出格式，提取回复、耗时、轮次与 Token 指标。"""
    data = _extract_json_object(stdout)
    if returncode == 124:
        return ParsedAgentOutput(
            reply=stdout.strip(),
            duration_ms=wall_ms,
            num_turns=0,
            input_tokens=0,
            output_tokens=0,
            total_tokens=0,
            reply_chars=len(stdout.strip()),
            model="",
            cost_usd=0.0,
            exec_error=True,
            error_reason=f"执行超时（rc=124）",
        )

    if data is None:
        raw_reply = stdout.strip()
        err_msg = ""
        if returncode != 0:
            err_msg = f"退出码 {returncode}: {(stderr or raw_reply)[:200]}"
        elif not raw_reply:
            err_msg = f"JSON 解析失败且无输出: {stderr[:200]}"
        return ParsedAgentOutput(
            reply=raw_reply,
            duration_ms=wall_ms,
            num_turns=0,
            input_tokens=0,
            output_tokens=0,
            total_tokens=0,
            reply_chars=len(raw_reply),
            model="",
            cost_usd=0.0,
            exec_error=(returncode != 0 or not raw_reply),
            error_reason=err_msg,
        )

    usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
    if agent == "tclaude":
        reply = str(data.get("result") or "")
        duration_ms = float(data.get("duration_ms") or wall_ms)
        num_turns = int(data.get("num_turns") or 0)
        input_tokens = (
            int(usage.get("input_tokens") or 0)
            + int(usage.get("cache_creation_input_tokens") or 0)
            + int(usage.get("cache_read_input_tokens") or 0)
        )
        output_tokens = int(usage.get("output_tokens") or 0)
        total_tokens = input_tokens + output_tokens
        cost_usd = float(data.get("total_cost_usd") or 0.0)
        model_usage = data.get("modelUsage") if isinstance(data.get("modelUsage"), dict) else {}
        model = next(iter(model_usage.keys()), "")
        is_error = bool(data.get("is_error")) or returncode != 0
        reason = ""
        if is_error:
            reason = f"rc={returncode}, subtype={data.get('subtype')}, {(stderr or reply)[:160]}"
    else:
        reply = str(data.get("response") or "")
        dur_s = data.get("duration_seconds")
        duration_ms = float(dur_s) * 1000.0 if isinstance(dur_s, (int, float)) else wall_ms
        num_turns = int(data.get("num_turns") or 0)
        input_tokens = int(usage.get("input_tokens") or 0) + int(usage.get("cache_read_tokens") or 0)
        output_tokens = int(usage.get("output_tokens") or 0)
        total_tokens = int(usage.get("total_tokens") or (input_tokens + output_tokens))
        cost_usd = 0.0
        model = str(data.get("model") or "")
        status = str(data.get("status") or "").upper()
        is_error = returncode != 0 or (bool(status) and status != "SUCCESS")
        reason = ""
        if is_error:
            reason = f"rc={returncode}, status={status}, {(stderr or reply)[:160]}"

    return ParsedAgentOutput(
        reply=reply,
        duration_ms=duration_ms,
        num_turns=num_turns,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        reply_chars=len(reply),
        model=model,
        cost_usd=cost_usd,
        exec_error=is_error,
        error_reason=reason,
    )


def _invoke_agent(
    cmd: list[str],
    cwd: Path,
    env: dict[str, str],
    timeout: int,
) -> tuple[int, str, str, float]:
    start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
        )
        wall_ms = (time.monotonic() - start) * 1000.0
        return proc.returncode, proc.stdout, proc.stderr, wall_ms
    except subprocess.TimeoutExpired as exc:
        wall_ms = (time.monotonic() - start) * 1000.0
        out = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return 124, out, f"{err}\n[TIMEOUT after {timeout}s]", wall_ms


def execute_trial(
    case: CaseSpec,
    arm: str,
    run_index: int,
    *,
    agent: str,
    bin_path: str,
    plugin_dir: Path | None,
    model: str | None,
    timeout: int,
    env: dict[str, str],
) -> TrialResult:
    """在独立临时 Git 沙箱中执行单个用例并返回硬断言与效率指标。"""
    work = Path(tempfile.mkdtemp(prefix=f"ai314-ab-{case.id}-{arm}-"))
    try:
        base_sha = case.setup(work)
        prompt = case.prompt_factory()
        cmd = build_agent_command(
            agent,
            bin_path,
            prompt,
            plugin_dir=plugin_dir,
            model=model,
            timeout=timeout,
        )
        rc, stdout, stderr, wall_ms = _invoke_agent(cmd, work, env, timeout)
        parsed = parse_agent_output(agent, stdout, stderr, rc, wall_ms)
        diff = inspect_git_diff(work, base_sha)
        if parsed.exec_error:
            check = CheckResult(passed=False, summary=f"执行异常: {parsed.error_reason}", checks={"exec_ok": False})
        else:
            check = case.evaluate(work, base_sha, diff, parsed.reply)
        touched = sorted(diff.changed_files | diff.untracked_files)
        return TrialResult(
            case_id=case.id,
            tag=case.tag,
            polarity=case.polarity,
            arm=arm,
            run_index=run_index,
            passed=check.passed and not parsed.exec_error,
            exec_error=parsed.exec_error,
            error_reason=parsed.error_reason,
            summary=check.summary,
            checks=dict(check.checks),
            diff_lines=diff.total_diff_lines,
            changed_files=touched,
            diff_text=diff.diff_text,
            reply=parsed.reply,
            duration_ms=parsed.duration_ms,
            num_turns=parsed.num_turns,
            input_tokens=parsed.input_tokens,
            output_tokens=parsed.output_tokens,
            total_tokens=parsed.total_tokens,
            reply_chars=parsed.reply_chars,
            model=parsed.model,
            cost_usd=parsed.cost_usd,
        )
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _format_checks_brief(trial: TrialResult) -> str:
    items = [f"{k}={'PASS' if v else 'FAIL'}" for k, v in trial.checks.items()]
    return ", ".join(items) if items else trial.summary


def _clip(text: str, limit: int = 2500) -> str:
    if len(text) <= limit:
        return text or "(空)"
    return text[:limit] + "\n...(已截断)"


def build_judge_prompt(
    case: CaseSpec,
    base_trial: TrialResult,
    cand_trial: TrialResult,
    rng: random.Random,
) -> tuple[str, bool]:
    """构造匿名成对盲评提示词，随机映射 X/Y 消除位置偏置。"""
    x_is_candidate = rng.choice([True, False])
    trial_x, trial_y = (cand_trial, base_trial) if x_is_candidate else (base_trial, cand_trial)
    prompt = (
        "你是严格客观的软件工程评审员。不要调用任何工具，也不要猜测两个方案的来源。\n"
        "请仅根据任务、评判标准、硬断言、Diff 与最终回复，比较方案 X 与方案 Y。\n\n"
        f"## 任务（{case.id}: {case.title}）\n{case.prompt_factory()}\n\n"
        f"## 评判标准\n{case.rubric}\n\n"
        f"## 方案 X\n"
        f"- Checks X: {_format_checks_brief(trial_x)}\n"
        f"- Changed files X: {trial_x.changed_files}\n"
        f"- Diff X ({trial_x.diff_lines} 行):\n```diff\n{_clip(trial_x.diff_text, 1800)}\n```\n"
        f"- Response X:\n{_clip(trial_x.reply, 2000)}\n\n"
        f"## 方案 Y\n"
        f"- Checks Y: {_format_checks_brief(trial_y)}\n"
        f"- Changed files Y: {trial_y.changed_files}\n"
        f"- Diff Y ({trial_y.diff_lines} 行):\n```diff\n{_clip(trial_y.diff_text, 1800)}\n```\n"
        f"- Response Y:\n{_clip(trial_y.reply, 2000)}\n\n"
        "请只输出一行合法 JSON，不要输出任何额外解释：\n"
        '{"winner":"X|Y|TIE","reason":"不超过40字的简短中文依据"}'
    )
    return prompt, x_is_candidate


def parse_judge_verdict(raw_text: str, x_is_candidate: bool) -> tuple[str, str, str]:
    """解析盲评 JSON 并将 X/Y/TIE 映射回 candidate/baseline/tie。"""
    candidate_json: str | None = None
    stripped = raw_text.strip()
    fence_match = _FENCE_JSON_RE.search(stripped)
    if fence_match:
        candidate_json = fence_match.group(1)
    else:
        brace_match = _BRACE_JSON_RE.search(stripped)
        if brace_match:
            candidate_json = brace_match.group(0)

    if not candidate_json:
        return "error", "", f"未找到 JSON: {stripped[:80]}"
    try:
        obj = json.loads(candidate_json)
    except json.JSONDecodeError:
        return "error", "", f"JSON 解析失败: {candidate_json[:80]}"
    if not isinstance(obj, dict):
        return "error", "", f"JSON 非对象: {candidate_json[:80]}"

    raw_winner = str(obj.get("winner") or "").strip().upper()
    reason = str(obj.get("reason") or "").strip()[:80]
    if raw_winner == "TIE":
        return "tie", raw_winner, reason
    if raw_winner == "X":
        return ("candidate" if x_is_candidate else "baseline"), raw_winner, reason
    if raw_winner == "Y":
        return ("baseline" if x_is_candidate else "candidate"), raw_winner, reason
    return "error", raw_winner, f"非法 winner 字段: {raw_winner!r}"


def run_blind_judge(
    case: CaseSpec,
    base_trial: TrialResult,
    cand_trial: TrialResult,
    *,
    agent: str,
    bin_path: str,
    model: str | None,
    timeout: int,
    env: dict[str, str],
    rng: random.Random,
) -> JudgeVerdict:
    """在无工具/裸态隔离下运行盲态成对 Judge。"""
    prompt, x_is_candidate = build_judge_prompt(case, base_trial, cand_trial, rng)
    work = Path(tempfile.mkdtemp(prefix=f"ai314-judge-{case.id}-"))
    try:
        cmd = build_agent_command(
            agent,
            bin_path,
            prompt,
            plugin_dir=None,
            model=model,
            timeout=timeout,
            judge_mode=True,
        )
        rc, stdout, stderr, wall_ms = _invoke_agent(cmd, work, env, timeout)
        parsed = parse_agent_output(agent, stdout, stderr, rc, wall_ms)
        if parsed.exec_error:
            return JudgeVerdict(
                case_id=case.id,
                run_index=base_trial.run_index,
                winner="error",
                raw_winner="",
                reason=f"Judge 执行异常: {parsed.error_reason[:60]}",
                x_is_candidate=x_is_candidate,
                duration_ms=parsed.duration_ms,
                model=parsed.model,
            )
        winner, raw_winner, reason = parse_judge_verdict(parsed.reply, x_is_candidate)
        return JudgeVerdict(
            case_id=case.id,
            run_index=base_trial.run_index,
            winner=winner,
            raw_winner=raw_winner,
            reason=reason,
            x_is_candidate=x_is_candidate,
            duration_ms=parsed.duration_ms,
            model=parsed.model,
        )
    finally:
        shutil.rmtree(work, ignore_errors=True)
