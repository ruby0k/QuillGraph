"""
Story-file persistence: every session writes its prose to ``stories/<id>.txt``
as it is generated, so a full readable novel accumulates turn by turn.
Ported from the diploma's ``Tools/narrative_io.py``.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, Any
from datetime import datetime


def _get_dir() -> Path:
    return Path(os.environ.get("NARRATIVE_DIR") or "stories")


def _safe_name(text: str, max_len: int = 120) -> str:
    name = re.sub(r"[^A-Za-z0-9._-]", "_", text)
    if len(name) > max_len:
        name = name[:max_len]
    return name or "session"


def get_story_path(thread_id: str) -> Path:
    return _get_dir() / f"{_safe_name(thread_id)}.txt"


def ensure_dir(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_tail(path: Path, max_chars: int = 1200) -> str:
    try:
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")[-max_chars:]
    except Exception:
        return ""


HEADER_DIVIDER = "=== START OF STORY ==="


def write_header_if_new(path: Path, title: str = "Adventure Chronicle",
                        meta: Dict[str, Any] | None = None) -> None:
    if path.exists() and path.stat().st_size > 0:
        return
    ensure_dir(path)
    try:
        lines = [title, f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"]
        if meta:
            for k, v in meta.items():
                if v is not None and v != "":
                    val = str(v).strip().replace("\r", "").replace("\n", " ")
                    lines.append(f"{k}: {val}")
        content = "\n".join(lines) + f"\n\n{HEADER_DIVIDER}\n"
        path.write_text(content, encoding="utf-8")
    except Exception:
        pass


def append_paragraph(path: Path, text: str) -> None:
    ensure_dir(path)
    paragraph = (text or "").strip()
    if not paragraph:
        return
    try:
        with path.open("a", encoding="utf-8") as f:
            f.write("\n\n" + paragraph)
    except Exception:
        pass


def _split_after_header(text: str) -> str:
    if HEADER_DIVIDER in text:
        return text.split(HEADER_DIVIDER, 1)[1].strip()
    parts = text.splitlines()
    idx = 0
    while idx < len(parts):
        if parts[idx].strip() == "":
            return "\n".join(parts[idx + 1:])
        idx += 1
    return text


def count_paragraphs(path: Path) -> int:
    """Approximate number of narrative paragraphs after the header,
    excluding chapter headings, end markers and dividers."""
    try:
        if not path.exists():
            return 0
        body = _split_after_header(path.read_text(encoding="utf-8", errors="ignore"))
        if not body:
            return 0
        raw_blocks = [b.strip() for b in body.split("\n\n") if b.strip()]
        narrative_blocks = []
        for b in raw_blocks:
            if b.lower().startswith("chapter ") or b.lower() == "the end":
                continue
            if b.startswith("===") or b.startswith("---"):
                continue
            narrative_blocks.append(b)
        return len(narrative_blocks)
    except Exception:
        return 0


def append_heading(path: Path, heading: str) -> None:
    ensure_dir(path)
    try:
        with path.open("a", encoding="utf-8") as f:
            f.write("\n\n" + heading.strip() + "\n")
    except Exception:
        pass


def append_end_marker(path: Path, label: str = "The End") -> None:
    try:
        ensure_dir(path)
        existing = path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""
        if label.strip().lower() in existing.lower():
            return
        with path.open("a", encoding="utf-8") as f:
            f.write("\n\n" + label.strip() + "\n")
    except Exception:
        pass


__all__ = [
    "get_story_path", "ensure_dir", "read_tail", "write_header_if_new",
    "append_paragraph", "count_paragraphs", "append_heading", "append_end_marker",
]
