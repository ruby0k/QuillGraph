"""
Character Agents: the parallel NPC sub-agents spawned by the Characters
Coordinator. One agent role-plays one NPC (concurrently), reasoning from that
character's backstory, goals, personality and current condition.
"""
from langchain_core.prompts import ChatPromptTemplate

import Globals
from Globals import State, CharacterActionProposal
from Nodes._context import build_context, parallel_map, log_node

__all__ = ['char_node']

ca_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.CHARACTER_AGENT_SYSTEM_PROMPT),
    ("user",
     "You are {name}.\nBackstory: {backstory}\nGoals: {goals}\nStyle: {style}\n"
     "Current condition: {condition}\nFocus this turn: {focus}\n\n"
     "Player action: {action}\nScene:\n{data}\n\n"
     "Decide {name}'s reaction this turn."),
])

ca_chain = ca_prompt | Globals.llm_agent.with_structured_output(CharacterActionProposal)


def char_node(state: State) -> State:
    if not state.character_configs:
        state.character_proposals = []
        return state

    data = build_context(state)
    action = state.intend_description
    by_name = {c.name: c for c in state.characters}

    def _run(cfg):
        ch = by_name.get(cfg.name)
        if ch is None:
            return None
        proposal: CharacterActionProposal = ca_chain.invoke({
            "name": ch.name,
            "backstory": ch.backstory,
            "goals": ch.goals,
            "style": ch.style,
            "condition": ch.state.value,
            "focus": cfg.focus,
            "action": action,
            "data": data,
        })
        if not proposal.name:
            proposal.name = ch.name
        return proposal

    state.character_proposals = parallel_map(_run, state.character_configs)
    log_node(state, "character_agents", "AGENT",
             {"chars": [c.name for c in state.character_configs]},
             [f"{p.name}: {p.visible_action}" for p in state.character_proposals])
    return state
