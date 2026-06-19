"""
State Extractor: the commit half of the logic engine.

It takes the Game Master's proposed ``StateUpdates`` (plus any battle result) and
applies them to the authoritative world state, enforcing the irreversible-state
rules (``is_not_reverted``). Separating "decide" (Master) from "commit" (here)
means every state change is explicit, validated, and free of the model's prose.

This node is deterministic - no LLM call. The Master already produced strict
structured output, so extraction is the strict, rule-checked application of it.
"""
from typing import Callable, List, TypeVar

from Globals import State, is_not_reverted, get_from_list

__all__ = ['ex_node']

T = TypeVar("T")


def _apply(updates: List[T] | None, current: List[T], get_state: Callable[[T], object]) -> None:
    if not updates:
        return
    for upd in updates:
        old = get_from_list(upd, current)
        if not old:
            current.append(upd)
            continue
        if not is_not_reverted(get_state(old), get_state(upd)):
            print(f"[StateExtractor] illegal reversion dropped: {getattr(old, 'name', old)}")
            continue
        current.remove(old)
        current.append(upd)


def ex_node(state: State) -> State:
    updates = state.proposed_updates
    if updates is None:
        return state

    # Events
    if updates.events:
        for ev in updates.events:
            if not ev.turn:
                ev.turn = state.turn
        state.events += updates.events

    # World (forward-only)
    if updates.updates_world is not None and state.world is not None:
        if is_not_reverted(state.world.state, updates.updates_world.state):
            state.world = updates.updates_world

    # Mission (None-safe; never rewind a phase)
    if updates.updates_mission is not None:
        if updates.new_mission_flag or state.current_mission is None:
            state.missions.append(updates.updates_mission)
            state.current_mission = updates.updates_mission
        elif is_not_reverted(state.current_mission.phase, updates.updates_mission.phase):
            state.current_mission = updates.updates_mission

    _apply(updates.updates_characters, state.characters, lambda c: c.state)
    _apply(updates.updates_objects, state.objects, lambda o: o.state)
    _apply(updates.updates_factions, state.factions, lambda f: f.state)
    _apply(updates.updates_places, state.places, lambda p: p.state)

    state.proposed_updates = None  # consumed
    return state
