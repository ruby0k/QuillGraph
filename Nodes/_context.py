"""
Shared helpers for building the prompt context dict and logging interactions.

The four "creative" nodes (arc manager, master, narrator, editor) all feed the
LLM the same view of the world, so the assembly lives here in one place. Events
are capped to the most recent few to keep the token count bounded as a story
grows long.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, List, Sequence, TypeVar

from Globals import State
from Tools.interactions_logger import log_interaction

MAX_EVENTS_IN_CONTEXT = 12

_T = TypeVar("_T")
_R = TypeVar("_R")


def parallel_map(func: Callable[[_T], _R], items: Sequence[_T],
                 max_workers: int = 6) -> List[_R]:
    """Run ``func`` over ``items`` concurrently (sub-agent swarm).

    LLM calls are I/O-bound, so threads give real parallelism. Items that raise
    are dropped (returned as None and filtered), so one failing sub-agent never
    breaks the turn.
    """
    items = list(items)
    if not items:
        return []
    if len(items) == 1:
        try:
            return [func(items[0])]
        except Exception:
            return []

    def _safe(it: _T):
        try:
            return func(it)
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=min(max_workers, len(items))) as pool:
        results = list(pool.map(_safe, items))
    return [r for r in results if r is not None]


def story_block(state: State) -> Dict[str, Any]:
    s = state.story
    if not s:
        return {}
    return {
        "genre": s.genre,
        "theme": s.theme,
        "setting": s.setting,
        "author_persona": s.persona,
        "style": s.narrative_style,
    }


def states_block(state: State) -> Dict[str, Any]:
    return {
        "world": state.world,
        "factions": state.factions,
        "characters": state.characters,
        "places": state.places,
        "objects": state.objects,
        "arcs": state.arcs,
        "missions": state.missions,
        "current_arc": state.current_arc,
        "current_mission": state.current_mission,
        "main_character": state.player,
        "events": state.events[-MAX_EVENTS_IN_CONTEXT:],
    }


def build_context(state: State, *, include_narrative: bool = False,
                  include_kb: bool = True) -> Dict[str, Any]:
    narrative = story_block(state)
    if include_narrative:
        narrative["past_narrative"] = state.narrative[-6:]
    data: Dict[str, Any] = {
        "narrative": narrative,
        "current_states": states_block(state),
        "player_action": {
            "intent": str(state.intend),
            "description": state.intend_description,
            "is_active": state.is_active_intend,
            "target": state.character_action_target,
            "speech": state.character_speech,
        },
    }
    if include_kb and state.kb_context:
        data["continuity_notes"] = state.kb_context
    if state.coordination_summary:
        data["coordination_report"] = state.coordination_summary
    if state.battle_result is not None:
        data["battle_result"] = state.battle_result.model_dump()
    return data


def log_node(state: State, node: str, model: str, prompt_vars: Any, output: Any) -> None:
    try:
        log_interaction(
            thread_id=state.thread_id,
            node=node,
            model=model,
            prompt_vars=prompt_vars if isinstance(prompt_vars, dict) else {"data": prompt_vars},
            output_text=str(output),
        )
    except Exception:
        pass
