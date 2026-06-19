"""
Input Validator: decide whether the processed action is physically possible
given the protagonist's current state. Previously a TODO stub in PlotCouncil;
now implemented.

Trivial intents ("begin", "wait") and the no-player case short-circuit to valid
without an LLM call, which also guarantees the validate -> retry loop terminates.
"""
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

import Globals
from Globals import State
from Nodes._context import log_node

__all__ = ['iv_node']

ALWAYS_VALID = {"begin", "wait", ""}


class IntendValidation(BaseModel):
    is_valid: bool = Field(True, description="Whether the action is possible right now")
    reason: str = Field("", description="Short in-world reason if the action is rejected")


iv_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.INPUT_VALIDATOR_SYSTEM_PROMPT),
    ("user",
     "Protagonist state: {character_state} (pilot: {pilot_state})\n"
     "Intended action: {intent} - {description}\n\n"
     "Is this action possible right now?"),
])

iv_chain = iv_prompt | Globals.llm_iv.with_structured_output(IntendValidation)


def iv_node(state: State) -> State:
    intent = str(state.intend or "").lower()
    if intent in ALWAYS_VALID or state.player is None:
        state.is_valid = True
        state.validation_note = ""
        return state

    result: IntendValidation = iv_chain.invoke({
        "character_state": state.player.state.value,
        "pilot_state": state.player.pilot_state.value if state.player.pilot_state else "n/a",
        "intent": intent,
        "description": state.intend_description,
    })

    state.is_valid = bool(result.is_valid)
    state.validation_note = result.reason or ""

    if not state.is_valid:
        print(f"[Validator] Rejected '{intent}': {state.validation_note}")

    log_node(state, "input_validator", "INPUT_VALIDATOR",
             {"intent": intent, "description": state.intend_description}, result)
    return state
