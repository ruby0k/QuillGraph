"""
State Validator: checks the merged coordination report for hard logical
contradictions (an NPC in two places, the dead acting, irreversible reversions).

If it finds a real conflict, it marks the coordination invalid; the graph then
loops back to the World Coordinator to regenerate - capped by ``coordination_retries``
so the swarm can never spin forever (the thesis's "Halt Problem" fail-safe).
"""
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

import Globals
from Globals import State, config
from Nodes._context import build_context, log_node

__all__ = ['sv_node', 'MAX_COORD_RETRIES']

MAX_COORD_RETRIES = config.get_int("SWARM_MAX_RETRIES", 2)


class Consistency(BaseModel):
    is_valid: bool = Field(True, description="True if the report is logically consistent")
    conflict: str = Field("", description="Short description of the contradiction, if any")


sv_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.STATE_VALIDATOR_SYSTEM_PROMPT),
    ("user",
     "Current state summary:\n{data}\n\n"
     "Proposed coordination report:\n{report}\n\n"
     "Is this report logically consistent?"),
])

sv_chain = sv_prompt | Globals.llm_sv.with_structured_output(Consistency)


def sv_node(state: State) -> State:
    # Nothing proposed, or validation disabled -> accept.
    if not state.coordination_summary or not config.get_bool("SWARM_VALIDATE", True):
        state.coordination_valid = True
        state.coordination_errors = ""
        return state

    # Already retried to the cap -> accept and move on (fail-safe).
    if state.coordination_retries >= MAX_COORD_RETRIES:
        state.coordination_valid = True
        return state

    try:
        result: Consistency = sv_chain.invoke({
            "data": build_context(state, include_kb=False),
            "report": state.coordination_summary,
        })
        state.coordination_valid = bool(result.is_valid)
        state.coordination_errors = result.conflict or ""
    except Exception as e:
        print(f"[StateValidator] skipped ({e})")
        state.coordination_valid = True
        return state

    if not state.coordination_valid:
        state.coordination_retries += 1
        print(f"[StateValidator] conflict (retry {state.coordination_retries}/"
              f"{MAX_COORD_RETRIES}): {state.coordination_errors}")

    log_node(state, "state_validator", "STATE_VALIDATOR",
             {"report": state.coordination_summary},
             {"valid": state.coordination_valid, "conflict": state.coordination_errors})
    return state
