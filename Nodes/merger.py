"""
Merger (Summarizer): aggregates the parallel sub-agent proposals into one
coordination report. This is deterministic - the proposals are already
structured, so no LLM call is needed; the report becomes advisory context for the
State Validator and the Game Master.
"""
from Globals import State

__all__ = ['merger_node']


def merger_node(state: State) -> State:
    lines = []

    if state.place_proposals:
        lines.append("Locations:")
        for p in state.place_proposals:
            if p.summary or p.place:
                detail = p.summary
                if p.place is not None:
                    detail = f"{detail} [state: {p.place.state.value}]".strip()
                lines.append(f"  - {p.name}: {detail}")

    if state.character_proposals:
        lines.append("Characters:")
        for c in state.character_proposals:
            bits = []
            if c.visible_action:
                bits.append(c.visible_action)
            if c.dialogue:
                bits.append(f'says: "{c.dialogue}"')
            if c.proposed_state is not None:
                bits.append(f"[condition: {c.proposed_state.value}]")
            if not bits and c.summary:
                bits.append(c.summary)
            lines.append(f"  - {c.name}: {'; '.join(bits)}")

    state.coordination_summary = "\n".join(lines)
    return state
