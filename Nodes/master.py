"""
Master / Game Master: the reasoning half of the logic engine.

Following the thesis's decoupling, the Master only *reasons and proposes* state
changes (as a ``StateUpdates`` object); it does not mutate the world. The State
Extractor commits those proposals. The Master also decides whether a turn needs a
dice-resolved encounter, setting ``state.encounter`` so the graph can route into
the battle node before committing.
"""
from langchain_core.prompts import ChatPromptTemplate

import Globals
from Globals import State, StateUpdates
from Nodes._context import build_context, log_node

__all__ = ['ms_node']

ms_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.MASTER_SYSTEM_PROMPT),
    ("user", "Process state changes and record events for this turn.\n{data}"),
])

ms_chain = ms_prompt | Globals.llm_ms.with_structured_output(StateUpdates)


def ms_node(state: State) -> State:
    state.turn += 1
    state.battle_result = None  # cleared each turn; set by the battle node if it runs

    result: StateUpdates = ms_chain.invoke({"data": build_context(state)})
    state.proposed_updates = result

    # Set the encounter now so the battle node can run before the extractor commits.
    if result.request_encounter and result.encounter and result.encounter.participants:
        state.encounter = result.encounter
    else:
        state.encounter = None

    log_node(state, "master", "MASTER", {"turn": state.turn}, result)
    return state
