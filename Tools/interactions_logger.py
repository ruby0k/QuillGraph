"""
Per-session logging of LLM interactions (prompts + outputs), redacted and
truncated. Writes to ``logs/<thread_id>.txt``. Logging must never crash the app,
so every write is best-effort. Ported from the diploma project.
"""
from __future__ import annotations

import os
import re
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from Globals import config

LOG_DIR = config.get_str("LOG_DIR", "logs")
LOG_LLM = config.get_bool("LOG_LLM", True)
LOG_PROMPTS = config.get_bool("LOG_PROMPTS", True)
LOG_OUTPUTS = config.get_bool("LOG_OUTPUTS", True)
LOG_MAX_FIELD_CHARS = config.get_int("LOG_MAX_FIELD_CHARS", 4000)


def _ensure_dir(p: Path) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)


def get_log_path(thread_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", thread_id) or "session"
    return Path(LOG_DIR) / f"{safe}.txt"


def _truncate(text: str, limit: int = LOG_MAX_FIELD_CHARS) -> str:
    if not isinstance(text, str):
        try:
            text = json.dumps(text, ensure_ascii=False)
        except Exception:
            text = str(text)
    if limit > 0 and len(text) > limit:
        return text[:limit] + "\n...[truncated]"
    return text


def _redact(text: str) -> str:
    if not isinstance(text, str):
        return text
    api = os.environ.get("GOOGLE_API_KEY")
    if api:
        text = text.replace(api, "[REDACTED_KEY]")
    chroma = os.environ.get("CHROMA_API_KEY")
    if chroma:
        text = text.replace(chroma, "[REDACTED_KEY]")
    text = re.sub(r"(?i)bearer\s+[A-Za-z0-9._-]+", "Bearer [REDACTED]", text)
    return text


def _safe_dump(obj: Any) -> str:
    try:
        if hasattr(obj, "model_dump_json"):
            return obj.model_dump_json()
        return json.dumps(obj, ensure_ascii=False, default=str)
    except Exception:
        return str(obj)


def format_entry(*, timestamp: Optional[str], thread_id: str, node: str, model: str,
                 prompt_vars: Optional[Dict[str, Any]] = None,
                 output_text: Optional[str] = None,
                 extras: Optional[Dict[str, Any]] = None) -> str:
    ts = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [f"[{ts}] node={node} model={model} thread={thread_id}"]
    if LOG_PROMPTS and prompt_vars:
        lines.append("-- prompt --")
        lines.append(_truncate(_redact(_safe_dump(prompt_vars))))
    if LOG_OUTPUTS and output_text is not None:
        lines.append("-- output --")
        lines.append(_truncate(_redact(str(output_text))))
    if extras:
        lines.append("-- extras --")
        lines.append(_truncate(_redact(_safe_dump(extras))))
    lines.append("")
    return "\n".join(lines)


def append_log(thread_id: str, entry: str) -> None:
    if not LOG_LLM:
        return
    path = get_log_path(thread_id)
    _ensure_dir(path)
    try:
        with path.open("a", encoding="utf-8") as f:
            f.write(entry)
    except Exception:
        pass


def log_interaction(*, thread_id: Optional[str], node: str, model: str,
                    prompt_vars: Optional[Dict[str, Any]] = None,
                    output_text: Optional[str] = None,
                    extras: Optional[Dict[str, Any]] = None) -> None:
    """Append a formatted entry to the per-thread log if logging is enabled."""
    if not LOG_LLM:
        return
    tid = thread_id or "session"
    append_log(tid, format_entry(
        timestamp=None, thread_id=tid, node=node, model=model,
        prompt_vars=prompt_vars, output_text=output_text, extras=extras,
    ))


__all__ = ["get_log_path", "log_interaction"]
