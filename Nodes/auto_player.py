"""
Auto Player: when autonomous mode is on, the LLM plays the protagonist.

Was an empty stub in PlotCouncil. It chooses one concrete, in-character action
from the persona and the recent story, then writes the same state fields the
Input Processor would, so the rest of the pipeline is identical.
"""
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

import Globals
from Globals import State, ActiveAction, PassiveAction
from Nodes._context import log_node

__all__ = ['ap_node']


class AutoAction(BaseModel):
    intend: str = Field("", description="Short snake_case label for the chosen action")
    mapped_intend: ActiveAction | PassiveAction | None = Field(
        None, description="The closest action from the vocabulary")
    description: str = Field("", description="One sentence describing the action")
    player_speech: str = Field("", description="Anything the protagonist says, if any")


ap_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.AUTO_PLAYER_SYSTEM_PROMPT),
    ("user",
     "Persona:\n  Name: {name}\n  Backstory: {backstory}\n  Goals: {goals}\n"
     "  Style: {style}\n  Risk tolerance: {risk}\n  Creativity: {creativity}\n\n"
     "Recent story:\n{recent}\n\n"
     "Recent actions (avoid repeating): {recent_actions}\n\n"
     "Choose your single action for this turn."),
])

ap_chain = ap_prompt | Globals.llm_ap.with_structured_output(AutoAction)


def ap_node(state: State) -> State:
    # Opening turn: let the master/narrator set the scene first.
    if (state.user_in or "").strip() in {"__START__", ""} and not state.narrative:
        state.intend = "begin"
        state.intend_description = "The opening scene of the story begins."
        state.is_active_intend = True
        state.character_speech = ""
        return state

    p = state.player
    recent = "\n".join(state.narrative[-3:]) if state.narrative else "The story is just beginning."
    recent_actions = "; ".join(
        e.name for e in state.events[-4:]) if state.events else "none yet"

    result: AutoAction = ap_chain.invoke({
        "name": p.name if p else "the protagonist",
        "backstory": p.backstory if p else "",
        "goals": p.goals if p else "",
        "style": p.style if p else "",
        "risk": p.risk_tolerance if p else "medium",
        "creativity": p.creativity if p else "medium",
        "recent": recent,
        "recent_actions": recent_actions,
    })

    state.intend = result.intend or "act"
    state.intend_description = result.description or "The protagonist acts."
    state.is_active_intend = result.mapped_intend in ActiveAction
    state.character_speech = result.player_speech or ""
    state.is_valid = True

    print(f"[AutoPlayer] {state.intend_description}")
    log_node(state, "auto_player", "AUTO_PLAYER", {"recent": recent}, result)
    return state
