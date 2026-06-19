"""
Arc Manager: maintain coherent story arcs and pace the narrative.

When novel mode is on, it nudges the arc toward the phase suggested by how far
the story has progressed toward its target length, so the engine can build,
climax and resolve on its own instead of meandering forever.
"""
from typing import List, Optional

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

import Globals
from Globals import State, is_not_reverted, Arc, ArcPhase, ARC_PHASE_LABELS, config
from Nodes._context import build_context, log_node

__all__ = ['am_node']

_PHASES: List[ArcPhase] = [
    ArcPhase.BUILD, ArcPhase.BUILD_CLIMAX, ArcPhase.CLIMAX,
    ArcPhase.POST_CLIMAX, ArcPhase.FINISHED,
]


class StoryDirection(BaseModel):
    arc: Optional[Arc] = Field(None, description="The arc to create or the updated current arc")
    progression: str = Field("", description="A note on how the arc is progressing")


am_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.ARC_MANAGER_SYSTEM_PROMPT),
    ("user",
     "Create a new arc or advance the current one.\n"
     "Novel mode: {novel}\nStory progress: {progress}%\nSuggested phase: {phase}\n\n{data}"),
])

am_chain = am_prompt | Globals.llm_am.with_structured_output(StoryDirection)


def _suggested_phase(state: State) -> ArcPhase:
    if not state.novel_enabled:
        return state.current_arc.phase if state.current_arc else ArcPhase.BUILD
    splits_raw = config.get_list("NOVEL_PHASE_SPLITS", ["15", "35", "65", "85"])
    try:
        splits = [float(s) for s in splits_raw]
    except ValueError:
        splits = [15.0, 35.0, 65.0, 85.0]
    pct = state.novel_progress * 100
    idx = sum(1 for s in splits if pct >= s)
    return _PHASES[min(idx, len(_PHASES) - 1)]


def am_node(state: State) -> State:
    # First node of each turn: reset the per-turn self-correction counters so the
    # swarm-retry and editor-retry fail-safes start fresh.
    state.coordination_retries = 0
    state.coordination_summary = ""
    state.coordination_valid = True
    state.editor_retries = 0
    state.editor_feedback = ""

    suggested = _suggested_phase(state)

    result: StoryDirection = am_chain.invoke({
        "data": build_context(state),
        "novel": state.novel_enabled,
        "progress": int(state.novel_progress * 100),
        "phase": suggested.value,
    })

    if result.arc is not None:
        if state.current_arc is None:
            state.arcs.append(result.arc)
            state.current_arc = result.arc
            print(f"[ArcManager] New arc: {result.arc.name}")
        elif is_not_reverted(state.current_arc.phase, result.arc.phase):
            if state.current_arc.name != result.arc.name:
                state.arcs.append(result.arc)
                print(f"[ArcManager] Arc transition -> {result.arc.name}")
            state.current_arc = result.arc

    if state.current_arc is not None:
        state.arc_phase_label = ARC_PHASE_LABELS.get(state.current_arc.phase.value, "Setup")

    log_node(state, "arc_manager", "ARC_MANAGER", {"suggested_phase": suggested.value}, result)
    return state
