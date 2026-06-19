"""
Minimal deterministic-friendly D&D 5e battle simulation (MVP).

Scope:
- Initiative (attack_bonus used as the order tiebreaker in this MVP)
- Attack rolls (d20 + attack_bonus) with natural-20 crits and AC checks
- Damage from a single dice string (e.g. "1d8+3"); HP tracking; down at hp <= 0
- Ends when one side is fully down or the round cap is reached

Uses ``Tools.dice.roll`` for all dice so combat stays consistent with the app.
Ported from the diploma's ``Mechanics/dnd5e.py``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Literal, Dict, Any

from Tools.dice import roll as dice_roll


@dataclass
class Fighter:
    name: str
    ac: int
    max_hp: int
    hp: int
    attack_bonus: int
    damage_dice: str
    side: Literal["party", "enemies"]

    @property
    def alive(self) -> bool:
        return self.hp > 0


def _d20() -> int:
    return int(dice_roll("1d20")["total"])


def _damage(damage_dice: str) -> int:
    return max(0, int(dice_roll(damage_dice)["total"]))


def _pick_target(actors: List[Fighter], attacker: Fighter) -> Optional[Fighter]:
    opponents = [f for f in actors if f.side != attacker.side and f.alive]
    if not opponents:
        return None
    # Focus fire: lowest HP opponent, then lowest AC.
    opponents.sort(key=lambda x: (x.hp, x.ac))
    return opponents[0]


def simulate_encounter(participants: List[Dict[str, Any]], round_cap: int = 20) -> Dict[str, Any]:
    """Simulate a simple encounter and return a structured result dict.

    participants: list of dicts with keys
        name, ac, max_hp, hp, attack_bonus, damage_dice, side in {"party","enemies"}.
    """
    fighters: List[Fighter] = [
        Fighter(
            name=p["name"], ac=int(p["ac"]), max_hp=int(p["max_hp"]), hp=int(p["hp"]),
            attack_bonus=int(p["attack_bonus"]), damage_dice=str(p["damage_dice"]),
            side=p.get("side", "party"),
        )
        for p in participants
    ]

    # Initiative: single d20; higher acts first; ties broken by attack_bonus then name.
    init = [(f, _d20()) for f in fighters]
    order = [f for f, _ in sorted(init, key=lambda t: (-t[1], -t[0].attack_bonus, t[0].name))]

    log: List[Dict[str, Any]] = []
    rounds = 0
    while rounds < round_cap:
        rounds += 1
        for actor in order:
            if not actor.alive:
                continue
            party_alive = any(f.alive for f in fighters if f.side == "party")
            enemies_alive = any(f.alive for f in fighters if f.side == "enemies")
            if not party_alive or not enemies_alive:
                break

            target = _pick_target(fighters, actor)
            if target is None:
                break

            d20 = _d20()
            is_crit = d20 == 20
            total_attack = d20 + actor.attack_bonus
            if is_crit or total_attack >= target.ac:
                dmg = _damage(actor.damage_dice)
                if is_crit:
                    dmg *= 2
                target.hp -= dmg
                log.append({
                    "actor": actor.name, "action": "crit" if is_crit else "attack",
                    "target": target.name, "roll": d20, "damage": dmg,
                })
                if target.hp <= 0:
                    log.append({"actor": target.name, "action": "down"})
            else:
                log.append({"actor": actor.name, "action": "miss", "target": target.name, "roll": d20})

        party_alive = any(f.alive for f in fighters if f.side == "party")
        enemies_alive = any(f.alive for f in fighters if f.side == "enemies")
        if not party_alive or not enemies_alive:
            break

    winner: Optional[str] = None
    party_alive = any(f.alive for f in fighters if f.side == "party")
    enemies_alive = any(f.alive for f in fighters if f.side == "enemies")
    if party_alive and not enemies_alive:
        winner = "party"
    elif enemies_alive and not party_alive:
        winner = "enemies"

    return {
        "rounds": rounds,
        "winner": winner,
        "log": log,
        "participants": [
            {
                "name": f.name, "ac": f.ac, "max_hp": f.max_hp, "hp": f.hp,
                "attack_bonus": f.attack_bonus, "damage_dice": f.damage_dice, "side": f.side,
            }
            for f in fighters
        ],
    }


__all__ = ["simulate_encounter"]
