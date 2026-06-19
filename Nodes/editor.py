"""
Editor: the quality firewall.

It polishes the narrator's draft for clarity, tone and continuity AND acts as a
firewall: if the draft still has a serious problem (wrong perspective, leaked
mechanics/numbers, continuity break, banned clichés), it can reject the draft and
send it back to the Narrator for a rewrite. A retry cap guarantees the loop always
terminates (the thesis's "Halt Problem" fail-safe), after which the edited text is
accepted regardless.
"""
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate

import Globals
from Globals import State, config
from Nodes._context import build_context, log_node

__all__ = ['ed_node', 'MAX_EDITOR_RETRIES']

MAX_EDITOR_RETRIES = config.get_int("EDITOR_MAX_RETRIES", 1)


class EditedNarrative(BaseModel):
    text: str = Field("", description="The edited, polished narrative prose")
    approved: bool = Field(True, description="False only if the draft needs a Narrator rewrite")
    feedback: str = Field("", description="If not approved, the specific problems to fix")


ed_prompt = ChatPromptTemplate.from_messages([
    ("system", Globals.EDITOR_SYSTEM_PROMPT + """

You also act as a quality gate. Set approved=false ONLY for serious failures you
cannot fix by light editing: wrong narrative perspective/tense, raw game mechanics
or numbers leaking into prose, a continuity/state contradiction, or pervasive
clichés. In that case put the specific problems in 'feedback'. Otherwise polish the
text and set approved=true. Always return your best edited 'text' regardless."""),
    ("user", "Edit and polish the draft narration.\nDraft:\n{draft}\n\nContext:\n{data}"),
])

ed_chain = ed_prompt | Globals.llm_ed.with_structured_output(EditedNarrative)


def ed_node(state: State) -> State:
    draft = state.narrative[-1] if state.narrative else ""

    result: EditedNarrative = ed_chain.invoke({
        "draft": draft,
        "data": build_context(state, include_narrative=True),
    })

    edited = result.text or draft

    # Reject -> rewrite, but only while under the retry cap.
    if not result.approved and state.editor_retries < MAX_EDITOR_RETRIES:
        state.editor_retries += 1
        state.editor_feedback = result.feedback or "improve quality and consistency"
        print(f"[Editor] rejected draft (rewrite {state.editor_retries}/{MAX_EDITOR_RETRIES}): "
              f"{state.editor_feedback}")
        log_node(state, "editor", "EDITOR", {"turn": state.turn}, "REJECTED -> rewrite")
        return state  # graph routes back to the narrator

    # Approved (or cap reached): commit the edited prose as the final output.
    if state.narrative:
        state.narrative[-1] = edited
    else:
        state.narrative.append(edited)
    state.user_out = edited
    state.editor_feedback = ""

    log_node(state, "editor", "EDITOR", {"turn": state.turn}, edited)
    return state
