"""
Input Processor: turn the player's free text into a structured intent.

Handles two sentinels:
- "__START__" (or empty input): open the story without calling the LLM.
- a failed prior validation: fall back to a silent WAIT for this turn.
"""
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

import Globals
from Globals import State, ActiveAction, PassiveAction
from Nodes._context import log_node

__all__ = ['ip_node']

START_SENTINELS = {"__START__", "__auto__", "__AUTO__", ""}


class PlayersIntend(BaseModel):
    intend: str = Field("", description="Short snake_case label for the player's action")
    mapped_intend: ActiveAction | PassiveAction | None = Field(
        None, description="The closest action from the vocabulary")
    description: str = Field("", description="One-sentence description of the action")
    player_speech: str = Field("", description="The player's spoken words, if any")


ip_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.INPUT_PROCESSOR_SYSTEM_PROMPT),
    ("user", "Protagonist: {player_name}\nCurrent situation: {situation}\n\nPlayer input: {user_in}"),
])

ip_chain = ip_prompt | Globals.llm_ip.with_structured_output(PlayersIntend)


def ip_node(state: State) -> State:
    # Retry path: previous validation rejected the action -> wait this turn.
    if not state.is_valid:
        state.is_valid = True
        state.intend = "wait"
        state.intend_description = "The protagonist waits and observes for a moment."
        state.is_active_intend = False
        state.character_speech = ""
        state.character_action_target = None
        return state

    user_in = (state.user_in or "").strip()

    # Opening / autonomous handoff: let the master + narrator open the scene.
    if user_in in START_SENTINELS:
        state.intend = "begin"
        state.intend_description = "The opening scene of the story begins."
        state.is_active_intend = True
        state.character_speech = ""
        state.character_action_target = None
        return state

    player_name = state.player.name if state.player else "the protagonist"
    situation = state.narrative[-1] if state.narrative else "The story is just beginning."

    result: PlayersIntend = ip_chain.invoke({
        "user_in": user_in,
        "player_name": player_name,
        "situation": situation,
    })

    state.intend = result.intend or "act"
    state.intend_description = result.description or user_in
    state.is_active_intend = result.mapped_intend in ActiveAction
    state.character_speech = result.player_speech or ""

    log_node(state, "input_processor", "INPUT_PROCESSOR", {"user_in": user_in}, result)
    return state
