"""
Characters Coordinator: the hierarchical head of the NPC swarm.

It decides which non-player characters act this turn and emits one AgentConfig
per NPC. The Character Agents then role-play those NPCs in parallel. It is given
the canonical cast so it cannot invent characters.
"""
from typing import List

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

import Globals
from Globals import State, AgentConfig
from Nodes._context import build_context, log_node

__all__ = ['cc_node']

MAX_CHARACTERS = 4


class CharacterPlan(BaseModel):
    configs: List[AgentConfig] = Field(default_factory=list)


cc_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.CHARACTERS_COORDINATOR_SYSTEM_PROMPT),
    ("user",
     "Cast (NPCs you may use, by exact name): {cast}\n"
     "Player action: {action}\n\nScene context:\n{data}\n\n"
     "Decide which NPCs act this turn."),
])

cc_chain = cc_prompt | Globals.llm_coord.with_structured_output(CharacterPlan)


def cc_node(state: State) -> State:
    player_name = state.player.name if state.player else ""
    npcs = [c for c in state.characters if c.name != player_name]
    cast = ", ".join(c.name for c in npcs)

    if not cast:
        state.character_configs = []
        return state

    valid_names = {c.name for c in npcs}
    try:
        result: CharacterPlan = cc_chain.invoke({
            "cast": cast,
            "action": state.intend_description,
            "data": build_context(state),
        })
        # Keep only real cast members; never let the coordinator invent NPCs.
        configs = [c for c in result.configs if c.name in valid_names][:MAX_CHARACTERS]
    except Exception as e:
        print(f"[CharactersCoordinator] skipped ({e})")
        configs = []

    state.character_configs = configs
    log_node(state, "characters_coordinator", "COORD", {"cast": cast},
             [c.name for c in configs])
    return state
