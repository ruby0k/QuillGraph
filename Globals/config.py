"""
Centralised configuration helpers for Quillgraph.

The original projects read ``os.environ[...]`` directly, which raised a
``KeyError`` the moment any single variable was missing.  Quillgraph routes
everything through these helpers so a missing/blank value falls back to a sane
default instead of crashing the whole pipeline at import time.
"""
from __future__ import annotations

import os
from typing import List


def get_str(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    return value if (value is not None and value != "") else default


def get_int(name: str, default: int) -> int:
    try:
        value = os.environ.get(name)
        return int(value) if value not in (None, "") else default
    except (TypeError, ValueError):
        return default


def get_float(name: str, default: float) -> float:
    try:
        value = os.environ.get(name)
        return float(value) if value not in (None, "") else default
    except (TypeError, ValueError):
        return default


def get_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value in (None, ""):
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def get_list(name: str, default: List[str] | None = None) -> List[str]:
    value = os.environ.get(name)
    if value in (None, ""):
        return list(default or [])
    return [item.strip() for item in value.split(",") if item.strip()]


def require_api_key() -> str:
    """Return the Google API key or raise a clear, actionable error."""
    key = os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError(
            "GOOGLE_API_KEY is not set. Copy .env.example to .env and add your "
            "Google Gemini API key before running Quillgraph."
        )
    return key


# --- Default model tiers ---------------------------------------------------
# A "reasoning" tier for heavy creative/state work and a "fast" tier for cheap
# parsing/validation. Per-node variables override these.
REASONING_MODEL = get_str("REASONING_MODEL", "gemini-2.5-pro")
FAST_MODEL = get_str("FAST_MODEL", "gemini-2.5-flash")
