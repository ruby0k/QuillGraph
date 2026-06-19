"""
Finalize: the bookkeeping node that runs after the editor.

- Persists the turn's prose to ``stories/<thread_id>.txt`` (with a header and
  periodic chapter breaks).
- Tracks novel-mode progress from the paragraph count and, when the target is
  reached, marks the story finished (and auto-stops if configured).
- Generates a few suggested actions for the manual-play UI (best-effort).
"""
from typing import List

from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate

import Globals
from Globals import State, config
from Tools.narrative_io import (
    get_story_path, write_header_if_new, append_paragraph, append_heading,
    append_end_marker, count_paragraphs,
)
from Tools.knowledge_base import get_kb

__all__ = ['finalize_node']


class Suggestions(BaseModel):
    actions: List[str] = Field(default_factory=list,
                               description="2-4 short, concrete next actions the player could take")


_sugg_prompt = ChatPromptTemplate.from_messages([
    ("system", "You suggest possible next actions for a player in an interactive story. "
               "Return 3 short, concrete, varied options (a few words each), in second person."),
    ("user", "Latest scene:\n{scene}\n\nSuggest the player's next actions."),
])
_sugg_chain = _sugg_prompt | Globals.llm_kb.with_structured_output(Suggestions)


def _suggest(scene: str) -> List[str]:
    try:
        return (_sugg_chain.invoke({"scene": scene}).actions or [])[:4]
    except Exception:
        return []


def finalize_node(state: State) -> State:
    text = state.user_out or (state.narrative[-1] if state.narrative else "")
    path = get_story_path(state.thread_id)

    # Header (once) + the new paragraph.
    write_header_if_new(
        path,
        title=config.get_str("NARRATIVE_HEADER_TITLE", "Adventure Chronicle"),
        meta={
            "Genre": state.story.genre if state.story else "",
            "Setting": (state.story.setting if state.story else "")[:160],
            "Author persona": state.story.persona if state.story else "",
        },
    )
    append_paragraph(path, text)

    # Periodic chapter breaks.
    chapter_every = config.get_int("NARRATIVE_CHAPTER_EVERY_N_TURNS", 0)
    if chapter_every > 0 and state.turn > 0 and state.turn % chapter_every == 0:
        append_heading(path, f"Chapter {state.turn // chapter_every + 1}")

    # Mirror the turn into the KB for long-term continuity (no-op without Chroma).
    try:
        kb = get_kb()
        if kb.enabled and text:
            kb.add(text, {"kind": "narrative", "turn": state.turn, "thread": state.thread_id})
    except Exception:
        pass

    # Novel-mode progress.
    if state.novel_enabled:
        count = count_paragraphs(path)
        target = max(1, state.novel_target_paragraphs)
        state.novel_paragraph_count = count
        state.novel_progress = min(1.0, count / target)
        arc_finished = state.current_arc is not None and state.current_arc.phase.value == "finished"
        if state.novel_progress >= 1.0 or arc_finished:
            state.should_end = True
            if config.get_bool("NOVEL_AUTOSTOP", True):
                append_end_marker(path)
                state.game_over = True

    # Suggested actions for the manual-play UI (skip when autonomous or finished).
    if not state.autonomous and not state.game_over:
        state.suggested_actions = _suggest(text)
    else:
        state.suggested_actions = []

    return state
