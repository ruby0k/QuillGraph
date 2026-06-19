"""
Place Agents: the parallel location sub-agents spawned by the World Coordinator.

One agent runs per active location (concurrently). Each proposes how its own
location changes this turn. Their proposals are merged later by the Merger and
fed to the Game Master as advisory context.
"""
from langchain_core.prompts import ChatPromptTemplate

import Globals
from Globals import State, PlaceUpdateProposal
from Nodes._context import build_context, parallel_map, log_node

__all__ = ['place_node']

pa_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.PLACE_AGENT_SYSTEM_PROMPT),
    ("user",
     "Location: {place_name}\nFocus: {focus}\n"
     "Player action: {action}\n\nWorld context:\n{data}\n\n"
     "Describe how this location changes this turn."),
])

pa_chain = pa_prompt | Globals.llm_agent.with_structured_output(PlaceUpdateProposal)


def place_node(state: State) -> State:
    if not state.place_configs:
        state.place_proposals = []
        return state

    data = build_context(state)
    action = state.intend_description

    def _run(cfg):
        proposal: PlaceUpdateProposal = pa_chain.invoke({
            "place_name": cfg.name,
            "focus": cfg.focus,
            "action": action,
            "data": data,
        })
        if not proposal.name:
            proposal.name = cfg.name
        return proposal

    state.place_proposals = parallel_map(_run, state.place_configs)
    log_node(state, "place_agents", "AGENT", {"places": [c.name for c in state.place_configs]},
             [p.summary for p in state.place_proposals])
    return state
