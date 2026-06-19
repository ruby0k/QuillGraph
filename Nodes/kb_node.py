"""
Knowledge Base node: retrieve relevant lore / continuity for this turn and stash
it in ``state.kb_context`` for the master and narrator to use.

No-op when Chroma isn't configured (the KB simply returns nothing), so this node
is always safe to keep in the graph.
"""
from Globals import State
from Tools.knowledge_base import get_kb

__all__ = ['kb_node']


def kb_node(state: State) -> State:
    kb = get_kb()
    if not kb.enabled:
        state.kb_context = ""
        return state

    location = state.places[-1].name if state.places else state.world.name if state.world else ""
    character_names = ", ".join(c.name for c in state.characters[:6])
    query = " | ".join(filter(None, [
        state.intend_description,
        f"location: {location}" if location else "",
        f"characters: {character_names}" if character_names else "",
        state.current_arc.name if state.current_arc else "",
    ]))

    snippets = kb.query(query, k=4)
    state.kb_context = "\n".join(f"- {s}" for s in snippets) if snippets else ""
    return state
