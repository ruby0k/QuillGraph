"""
LLM factory for Quillgraph.

Every node gets its own ``ChatGoogleGenerativeAI`` instance so temperature,
top_p and token limits can be tuned per role from the ``.env`` file.  Each node
falls back to the shared REASONING/FAST tier when its specific override is
blank, so a minimal ``.env`` (just GOOGLE_API_KEY) still works.
"""
from __future__ import annotations

from langchain_google_genai import ChatGoogleGenerativeAI

from Globals import config

_API_KEY = config.require_api_key()


def _build_model(node: str, *, default_model: str, default_temp: float,
                 default_top_p: float = 0.9, default_max_tokens: int = 4096):
    """Build a model for ``node`` using ``<NODE>_MODEL`` etc. with fallbacks."""
    return ChatGoogleGenerativeAI(
        model=config.get_str(f"{node}_MODEL", default_model),
        temperature=config.get_float(f"{node}_TEMPERATURE", default_temp),
        top_p=config.get_float(f"{node}_TOP_P", default_top_p),
        max_output_tokens=config.get_int(f"{node}_MAX_OUT_TOKENS", default_max_tokens),
        google_api_key=_API_KEY,
    )


# Fast tier: cheap, low-temperature parsing & checking.
llm_ip = _build_model("INPUT_PROCESSOR", default_model=config.FAST_MODEL,
                      default_temp=0.8, default_top_p=0.8, default_max_tokens=2048)
llm_iv = _build_model("INPUT_VALIDATOR", default_model=config.FAST_MODEL,
                      default_temp=0.2, default_top_p=0.8, default_max_tokens=2048)
llm_kb = _build_model("KB", default_model=config.FAST_MODEL,
                      default_temp=0.1, default_top_p=0.9, default_max_tokens=2048)

# Coordinators decide which places/characters are active (fast, low temp).
llm_coord = _build_model("COORD", default_model=config.FAST_MODEL,
                         default_temp=0.3, default_top_p=0.9, default_max_tokens=2048)
# Place/Character sub-agents reason about one entity each.
llm_agent = _build_model("AGENT", default_model=config.FAST_MODEL,
                         default_temp=0.6, default_top_p=0.9, default_max_tokens=2048)
# State validator checks the merged coordination report for contradictions.
llm_sv = _build_model("STATE_VALIDATOR", default_model=config.FAST_MODEL,
                      default_temp=0.1, default_top_p=0.9, default_max_tokens=2048)

# Reasoning tier: creative + stateful work.
llm_ap = _build_model("AUTO_PLAYER", default_model=config.REASONING_MODEL,
                      default_temp=0.85, default_top_p=0.9, default_max_tokens=8192)
llm_ms = _build_model("MASTER", default_model=config.REASONING_MODEL,
                      default_temp=0.1, default_top_p=0.9, default_max_tokens=8192)
llm_am = _build_model("ARC_MANAGER", default_model=config.REASONING_MODEL,
                      default_temp=0.8, default_top_p=0.8, default_max_tokens=8192)
llm_na = _build_model("NARRATOR", default_model=config.REASONING_MODEL,
                      default_temp=0.85, default_top_p=0.9, default_max_tokens=8192)
llm_ed = _build_model("EDITOR", default_model=config.REASONING_MODEL,
                      default_temp=0.6, default_top_p=0.9, default_max_tokens=8192)

__all__ = ['llm_ip', 'llm_iv', 'llm_kb', 'llm_coord', 'llm_agent', 'llm_sv',
           'llm_ap', 'llm_ms', 'llm_am', 'llm_na', 'llm_ed']
