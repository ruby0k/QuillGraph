"""
Battle node: resolve a requested encounter with the deterministic 5e simulator.

Runs only when the master set ``state.encounter`` (a conditional edge skips this
node otherwise). Produces a ``BattleResult`` with a human-readable summary, syncs
surviving HP back onto matching characters, and records a battle Event. The
narrator then dramatizes the simulated outcome rather than inventing one.
"""
from typing import List, Dict, Any

from Globals import State, BattleResult, Event
from Mechanics.dnd5e import simulate_encounter

__all__ = ['battle_node']


def _summarize(result: BattleResult) -> str:
    downed = [c.name for c in result.participants if c.hp <= 0]
    survivors = [f"{c.name} ({c.hp}/{c.max_hp} HP)" for c in result.participants if c.hp > 0]
    winner = {
        "party": "the party prevailed",
        "enemies": "the enemies won",
        None: "the fight ended without a clear victor",
    }.get(result.winner, "the fight ended")
    parts = [f"After {result.rounds} round(s), {winner}."]
    if downed:
        parts.append("Down: " + ", ".join(downed) + ".")
    if survivors:
        parts.append("Standing: " + ", ".join(survivors) + ".")
    return " ".join(parts)


def battle_node(state: State) -> State:
    enc = state.encounter
    if not enc or not enc.participants:
        return state

    try:
        participants: List[Dict[str, Any]] = [c.model_dump() for c in enc.participants]
        result = BattleResult(**simulate_encounter(participants))
        result.summary = _summarize(result)
        state.battle_result = result

        # Sync surviving HP back onto matching characters' combat profiles.
        by_name = {p.name: p for p in result.participants}
        for ch in state.characters:
            if ch.name in by_name and ch.combat is not None:
                ch.combat.hp = by_name[ch.name].hp

        state.events.append(Event(
            name=f"Encounter (turn {state.turn})",
            description=enc.reason or "A battle was fought.",
            outcomes=result.summary,
            turn=state.turn,
        ))
        print(f"[Battle] {result.summary}")
    except Exception as e:
        print(f"[Battle] Simulation skipped: {e}")
        state.battle_result = None

    state.encounter = None
    return state
