"""把两端 Stop hook 的 stdin payload 归一化（Claude 为 snake_case，Antigravity 为 camelCase）。"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class HookInput:
    transcript: Path
    cwd: str
    session: str
    workspaces: tuple[str, ...] = ()


def parse(platform: str, raw: str) -> HookInput | None:
    try:
        d = json.loads(raw or "{}")
    except ValueError:
        return None
    if not isinstance(d, dict):
        return None
    ws_tuple: tuple[str, ...] = ()
    if platform == "antigravity":
        raw_ws = d.get("workspacePaths")
        if isinstance(raw_ws, list):
            ws_tuple = tuple(x.strip() for x in raw_ws if isinstance(x, str) and x.strip())
        tp = d.get("transcriptPath")
        cwd = ws_tuple[0] if ws_tuple else d.get("cwd", "")
        sid = d.get("conversationId")
    else:
        tp, cwd, sid = d.get("transcript_path"), d.get("cwd", ""), d.get("session_id")
    if not tp:
        return None
    return HookInput(Path(tp), cwd or "", sid or Path(tp).stem, ws_tuple)
