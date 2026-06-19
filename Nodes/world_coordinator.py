"""
World Coordinator: the hierarchical head of the location swarm.

It does not change the world itself; it decides which locations are active this
turn and emits one AgentConfig per place. The Place Agents then run in parallel
(see place_agent.py). Resets the swarm's proposals so a validator-triggered retry
starts clean.
"""
from typing import List

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

import Globals
from Globals import State, AgentConfig, config
from Nodes._context import build_context, log_node

__all__ = ['wc_node']

MAX_PLACES = 3


class PlacePlan(BaseModel):
    configs: List[AgentConfig] = Field(default_factory=list)


wc_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.WORLD_COORDINATOR_SYSTEM_PROMPT),
    ("user", "Decide the active locations for this turn.\n{data}"),
])

wc_chain = wc_prompt | Globals.llm_coord.with_structured_output(PlacePlan)


def wc_node(state: State) -> State:
    # Fresh swarm pass: clear last round's proposals.
    state.place_proposals = []
    state.character_proposals = []

    try:
        result: PlacePlan = wc_chain.invoke({"data": build_context(state)})
        configs = result.configs[:MAX_PLACES]
    except Exception as e:
        print(f"[WorldCoordinator] skipped ({e})")
        configs = []

    # Fallback: at least focus on the current/primary location.
    if not configs:
        if state.places:
            configs = [AgentConfig(name=state.places[-1].name, focus="current scene")]
        elif state.world:
            configs = [AgentConfig(name=state.world.name, focus="current scene")]

    state.place_configs = configs
    log_node(state, "world_coordinator", "COORD", {"turn": state.turn},
             [c.name for c in configs])
    return state
