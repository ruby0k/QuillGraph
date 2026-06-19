"""
Globals package: shared enums, the ordered state machine, LLM instances,
prompts and the typed story schema.

Import order matters here. We expose the LLMs and prompts first, then define the
enums and the ``STATE_ORDER`` machine, and only then import ``schemas`` (which
depends on the enums). ``.env`` must already be loaded before this package is
imported - the entrypoints (app.py / main.py / streamlit_app.py) guarantee that.
"""
from enum import Enum

from Globals.models import (
    llm_ip, llm_iv, llm_kb, llm_coord, llm_agent, llm_sv,
    llm_ap, llm_ms, llm_na, llm_ed, llm_am,
)
from Globals.prompts import (
    INPUT_PROCESSOR_SYSTEM_PROMPT,
    INPUT_VALIDATOR_SYSTEM_PROMPT,
    AUTO_PLAYER_SYSTEM_PROMPT,
    WORLD_COORDINATOR_SYSTEM_PROMPT,
    PLACE_AGENT_SYSTEM_PROMPT,
    CHARACTERS_COORDINATOR_SYSTEM_PROMPT,
    CHARACTER_AGENT_SYSTEM_PROMPT,
    STATE_VALIDATOR_SYSTEM_PROMPT,
    MASTER_SYSTEM_PROMPT,
    ARC_MANAGER_SYSTEM_PROMPT,
    NARRATOR_SYSTEM_PROMPT,
    EDITOR_SYSTEM_PROMPT,
)

__all__ = [
    'llm_ip', 'llm_iv', 'llm_kb', 'llm_coord', 'llm_agent', 'llm_sv',
    'llm_ap', 'llm_am', 'llm_ms', 'llm_na', 'llm_ed',
    'INPUT_PROCESSOR_SYSTEM_PROMPT',
    'INPUT_VALIDATOR_SYSTEM_PROMPT',
    'AUTO_PLAYER_SYSTEM_PROMPT',
    'WORLD_COORDINATOR_SYSTEM_PROMPT',
    'PLACE_AGENT_SYSTEM_PROMPT',
    'CHARACTERS_COORDINATOR_SYSTEM_PROMPT',
    'CHARACTER_AGENT_SYSTEM_PROMPT',
    'STATE_VALIDATOR_SYSTEM_PROMPT',
    'MASTER_SYSTEM_PROMPT',
    'ARC_MANAGER_SYSTEM_PROMPT',
    'NARRATOR_SYSTEM_PROMPT',
    'EDITOR_SYSTEM_PROMPT',
    'PassiveAction', 'ActiveAction',
    'CharacterState', 'PilotState', 'ObjectState', 'VehicleState',
    'MissionPhase', 'PlaceState', 'ArcPhase', 'WorldState', 'FactionState',
    'STATE_ORDER', 'is_not_reverted', 'ARC_PHASE_LABELS',
]


# Ordered state machines. Each state maps to a "progression level"; transitions
# are only allowed to a level >= the current one. This is what makes the world
# irreversible - the dead stay dead, destroyed things stay destroyed, and arcs
# never rewind. (Inherited from PlotCouncil's design.)
STATE_ORDER = {
    "FactionState": {"normal": 0, "disbanded": 1, "destroyed": 2},
    "WorldState": {"normal": 0, "destroyed": 1},
    "ArcPhase": {"build": 0, "build_climax": 1, "climax": 2, "post_climax": 3, "finished": 4},
    "CharacterState": {
        "alive": 0, "injured": 1, "sick": 1, "stunned": 2, "paralyzed": 2,
        "critical": 3, "incapacitated": 4, "mind_controlled": 4, "dead": 5,
    },
    "PilotState": {
        "piloting": 0, "mounted": 1, "in_vehicle": 1, "on_foot": 2,
        "ejected": 3, "incapacitated": 4,
    },
    "ObjectState": {"operational": 0, "damaged": 1, "critical": 2, "destroyed": 3},
    "VehicleState": {
        "operational": 0, "damaged": 1, "critical": 2, "unmanned": 2,
        "abandoned": 3, "destroyed": 4,
    },
    "MissionPhase": {
        "briefing": 0, "en_route": 1, "engaged": 2, "extraction": 3,
        "completed": 4, "failed": 4, "aborted": 4,
    },
    "PlaceState": {"normal": 0, "burns": 1, "destroyed": 2},
}


def is_not_reverted(old: Enum, new: Enum) -> bool:
    """True if ``new`` is the same or a later state than ``old``."""
    order = STATE_ORDER[type(old).__name__]
    return order[new.value] >= order[old.value]


# Human-friendly labels for the five narrative phases, used for the novel-mode
# progress display.
ARC_PHASE_LABELS = {
    "build": "Setup",
    "build_climax": "Rising Action",
    "climax": "Climax",
    "post_climax": "Resolution",
    "finished": "Ending",
}


class FactionState(str, Enum):
    NORMAL = "normal"
    DESTROYED = "destroyed"
    DISBANDED = "disbanded"


class WorldState(str, Enum):
    NORMAL = "normal"
    DESTROYED = "destroyed"


class ArcPhase(str, Enum):
    BUILD = "build"
    BUILD_CLIMAX = "build_climax"
    CLIMAX = "climax"
    POST_CLIMAX = "post_climax"
    FINISHED = "finished"


class CharacterState(str, Enum):
    ALIVE = "alive"
    DEAD = "dead"
    STUNNED = "stunned"
    PARALYZED = "paralyzed"
    INJURED = "injured"
    CRITICAL = "critical"
    INCAPACITATED = "incapacitated"
    SICK = "sick"
    MIND_CONTROLLED = "mind_controlled"


class PilotState(str, Enum):
    PILOTING = "piloting"
    ON_FOOT = "on_foot"
    EJECTED = "ejected"
    INCAPACITATED = "incapacitated"
    MOUNTED = "mounted"
    IN_VEHICLE = "in_vehicle"


class ObjectState(str, Enum):
    OPERATIONAL = "operational"
    DAMAGED = "damaged"
    CRITICAL = "critical"
    DESTROYED = "destroyed"


class VehicleState(str, Enum):
    OPERATIONAL = "operational"
    DAMAGED = "damaged"
    CRITICAL = "critical"
    DESTROYED = "destroyed"
    ABANDONED = "abandoned"
    UNMANNED = "unmanned"


class MissionPhase(str, Enum):
    BRIEFING = "briefing"
    EN_ROUTE = "en_route"
    ENGAGED = "engaged"
    EXTRACTION = "extraction"
    COMPLETED = "completed"
    FAILED = "failed"
    ABORTED = "aborted"


class PlaceState(str, Enum):
    NORMAL = "normal"
    BURNS = "burns"
    DESTROYED = "destroyed"


class PassiveAction(str, Enum):
    OBSERVE = "observe"
    SCAN = "scan"
    CHECK = "check"
    DIAGNOSE = "diagnose"
    ANALYZE = "analyze"
    LOOK = "look"
    LISTEN = "listen"
    WAIT = "wait"
    HIDE = "hide"
    PREPARE = "prepare"
    EXAMINE = "examine"
    INSPECT = "inspect"
    MONITOR = "monitor"
    WATCH = "watch"
    SURVEY = "survey"
    ASSESS = "assess"
    EVALUATE = "evaluate"
    STUDY = "study"
    REVIEW = "review"
    SENSOR = "sensor"
    DIAGNOSTIC = "diagnostic"


class ActiveAction(str, Enum):
    ATTACK = "attack"
    MOVE = "move"
    SPEAK = "speak"
    RUN = "run"
    FLEE = "flee"
    CHARGE = "charge"
    NEGOTIATE = "negotiate"
    GRAB = "grab"
    THROW = "throw"
    ACTIVATE = "activate"
    USE = "use"
    ENTER = "enter"
    LEAVE = "leave"
    FIGHT = "fight"
    STRIKE = "strike"
    SHOOT = "shoot"
    FIRE = "fire"
    ADVANCE = "advance"
    RETREAT = "retreat"
    CONFRONT = "confront"
    ENGAGE = "engage"
    TALK = "talk"
    SHOUT = "shout"
    COMMAND = "command"
    ORDER = "order"
    JUMP = "jump"
    CLIMB = "climb"
    OPEN = "open"
    CLOSE = "close"


from Globals.schemas import (  # noqa: E402  (must follow enum definitions)
    State, Story, Character, Place, World, Object, Faction, Arc, Mission, Event,
    CombatStats, Combatant, Encounter, BattleResult, AgentConfig,
    PlaceUpdateProposal, CharacterActionProposal, StateUpdates, get_from_list,
)

__all__ += [
    'State', 'Story', 'Character', 'Place', 'World', 'Object', 'Faction',
    'Arc', 'Mission', 'Event', 'CombatStats', 'Combatant', 'Encounter',
    'BattleResult', 'AgentConfig', 'PlaceUpdateProposal',
    'CharacterActionProposal', 'StateUpdates', 'get_from_list',
]
