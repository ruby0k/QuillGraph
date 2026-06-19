"""
Narrator: turn the turn's state and events into prose. Never changes state.
When a battle was simulated, the narrator dramatizes that exact outcome.
"""
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate

import Globals
from Globals import State
from Nodes._context import build_context, log_node

__all__ = ['na_node']


class Narrative(BaseModel):
    text: str = Field("", description="The narrative prose for this turn")


na_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.NARRATOR_SYSTEM_PROMPT),
    ("user", "Narrate this turn of the story.{revision}\n{data}"),
])

na_chain = na_prompt | Globals.llm_na.with_structured_output(Narrative)


def na_node(state: State) -> State:
    # If the Editor sent the draft back, this is a rewrite: drop the rejected draft
    # and incorporate the feedback.
    revision = ""
    if state.editor_feedback:
        revision = (f"\n\nThis is a REWRITE. The editor rejected the previous draft for: "
                    f"{state.editor_feedback}\nFix exactly these issues.")
        if state.narrative:
            state.narrative.pop()

    result: Narrative = na_chain.invoke({
        "revision": revision,
        "data": build_context(state, include_narrative=True),
    })
    state.narrative.append(result.text or "")
    log_node(state, "narrator", "NARRATOR", {"turn": state.turn, "rewrite": bool(revision)}, result.text)
    return state
