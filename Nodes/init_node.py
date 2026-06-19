"""
Initialise the world from the story configuration in ``.env``.

This is the hardened version of PlotCouncil's ``init_node``: booleans are parsed
correctly (the original treated the string "false" as truthy), missing factions /
characters degrade gracefully instead of raising, and pilots/combat stats are
optional. It runs once at the start of a session.
"""
from __future__ import annotations

import os

from Globals import (
    State, FactionState, CharacterState, PilotState, WorldState,
)
from Globals import config
from Globals.schemas import Character, Faction, Story, World, CombatStats
from Tools.knowledge_base import init_knowledge_base

__all__ = ['init_node']


def _enum_or(default, enum_cls, name: str):
    raw = os.environ.get(name)
    if not raw:
        return default
    try:
        return enum_cls(raw.strip().lower())
    except ValueError:
        return default


def _combat_for(prefix: str) -> CombatStats | None:
    """Read optional combat stats (PREFIX_AC etc.); default a profile for pilots."""
    keys = ["AC", "MAX_HP", "ATTACK_BONUS", "DAMAGE_DICE"]
    if not any(os.environ.get(f"{prefix}_{k}") for k in keys):
        return None
    max_hp = config.get_int(f"{prefix}_MAX_HP", 24)
    return CombatStats(
        ac=config.get_int(f"{prefix}_AC", 13),
        max_hp=max_hp,
        hp=max_hp,
        attack_bonus=config.get_int(f"{prefix}_ATTACK_BONUS", 4),
        damage_dice=config.get_str(f"{prefix}_DAMAGE_DICE", "1d8+2"),
    )


def _extract_factions(factions_str: str):
    factions = []
    for faction in [f.strip() for f in factions_str.split(',') if f.strip()]:
        up = faction.upper()
        factions.append(Faction(
            name=faction,
            state=_enum_or(FactionState.NORMAL, FactionState, f"FACTION_{up}_STATE"),
            description=os.environ.get(f"FACTION_{up}_DESCRIPTION", ""),
            members=[],
        ))
    return factions


def _extract_characters(characters_str: str, factions):
    characters = []
    for character in [c.strip() for c in characters_str.split(',') if c.strip()]:
        up = character.upper()
        is_pilot = config.get_bool(f"CHARACTER_{up}_IS_PILOT", False)
        faction_name = os.environ.get(f"CHARACTER_{up}_FACTION")
        characters.append(Character(
            name=os.environ.get(f"CHARACTER_{up}_NAME", character),
            backstory=os.environ.get(f"CHARACTER_{up}_BACKSTORY", ""),
            goals=os.environ.get(f"CHARACTER_{up}_GOAL", ""),
            style=os.environ.get(f"CHARACTER_{up}_STYLE", ""),
            risk_tolerance=os.environ.get(f"CHARACTER_{up}_RISK_TOLERANCE", "medium"),
            creativity=os.environ.get(f"CHARACTER_{up}_CREATIVITY_LEVEL", "medium"),
            is_pilot=is_pilot,
            state=_enum_or(CharacterState.ALIVE, CharacterState, f"CHARACTER_{up}_STATE"),
            pilot_state=_enum_or(PilotState.ON_FOOT, PilotState, f"CHARACTER_{up}_PILOT_STATE") if is_pilot else None,
            faction=next((f for f in factions if f.name == faction_name), None),
            combat=_combat_for(f"CHARACTER_{up}"),
        ))
    return characters


def init_node(state: State) -> State:
    # Idempotent: with a checkpointer the world persists across turns, so only
    # build it once. Subsequent turns skip straight through.
    if state.story is not None:
        return state

    state.story = Story(
        genre=config.get_str('STORY_GENRE', 'auto'),
        persona=config.get_str('STORY_AUTHOR_PERSONA', 'auto'),
        setting=config.get_str('STORY_SETTING', ''),
        theme=config.get_str('STORY_THEME', ''),
        narrative_style=config.get_str('STORY_NARRATIVE_STYLE', ''),
    )

    state.world = World(
        name=config.get_str('WORLD_NAME', 'The World'),
        description=config.get_str('WORLD_DESCRIPTION', ''),
        state=_enum_or(WorldState.NORMAL, WorldState, 'WORLD_STATE'),
    )

    state.turn = 0

    factions = _extract_factions(config.get_str('FACTIONS', ''))

    player_is_pilot = config.get_bool('PLAYER_IS_PILOT', False)
    player_faction = os.environ.get('PLAYER_FACTION')
    player = Character(
        name=config.get_str('PLAYER_NAME', 'The Protagonist'),
        backstory=config.get_str('PLAYER_BACKSTORY', ''),
        goals=config.get_str('PLAYER_GOAL', ''),
        style=config.get_str('PLAYER_STYLE', ''),
        risk_tolerance=config.get_str('PLAYER_RISK_TOLERANCE', 'medium'),
        creativity=config.get_str('PLAYER_CREATIVITY_LEVEL', 'high'),
        is_pilot=player_is_pilot,
        state=_enum_or(CharacterState.ALIVE, CharacterState, 'PLAYER_STATE'),
        pilot_state=_enum_or(PilotState.ON_FOOT, PilotState, 'PLAYER_PILOT_STATE') if player_is_pilot else None,
        faction=next((f for f in factions if f.name == player_faction), None),
        combat=_combat_for('PLAYER') or CombatStats(),
    )

    characters = _extract_characters(config.get_str('CHARACTERS', ''), factions)

    state.player = player
    state.characters = [player] + characters

    for faction in factions:
        faction.members += [c.name for c in state.characters if c.faction and c.faction.name == faction.name]
        state.factions.append(faction)

    # Session/mode flags from the environment (UI can override per turn).
    state.autonomous = config.get_bool('AUTONOMOUS_MODE', False)
    state.novel_enabled = config.get_bool('NOVEL_ENABLE', False)
    state.novel_target_paragraphs = config.get_int('NOVEL_TARGET_PARAGRAPHS', 80)

    # Best-effort knowledge-base seeding (no-op when Chroma isn't configured).
    try:
        init_knowledge_base()
    except Exception:
        pass

    return state
