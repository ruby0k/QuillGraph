"""
Typed story schema for Quillgraph.

Built on PlotCouncil's strongly-typed ``State`` model, hardened (optional fields
that were implicitly required) and extended with the features merged in from the
diploma project: dice combat, novel-mode pacing, knowledge-base continuity and
UI surface fields.
"""
from typing import List, Tuple, Optional, Dict, Any

from pydantic import BaseModel, Field

from Globals import (
    MissionPhase, CharacterState, PilotState, ObjectState, VehicleState,
    PlaceState, ArcPhase, WorldState, FactionState,
)

__all__ = [
    'Story', 'Character', 'Place', 'World', 'Object', 'State', 'Faction',
    'Arc', 'Mission', 'Event', 'CombatStats', 'Combatant', 'Encounter',
    'BattleResult', 'AgentConfig', 'PlaceUpdateProposal',
    'CharacterActionProposal', 'StateUpdates', 'get_from_list',
]


def get_from_list(obj, lst):
    """Find the entity in ``lst`` whose ``name`` matches ``obj.name``."""
    return next((item for item in lst if item.name == obj.name), None)


# --- Combat ---------------------------------------------------------------
class CombatStats(BaseModel):
    """5e-style combat profile attached to a character when relevant."""
    ac: int = 12
    max_hp: int = 20
    hp: int = 20
    attack_bonus: int = 3
    damage_dice: str = "1d6+1"


class Combatant(BaseModel):
    """A single participant in a simulated encounter."""
    name: str
    side: str = "party"  # "party" | "enemies"
    ac: int = 12
    max_hp: int = 20
    hp: int = 20
    attack_bonus: int = 3
    damage_dice: str = "1d6+1"


class Encounter(BaseModel):
    reason: str = ""
    participants: List[Combatant] = []


class BattleResult(BaseModel):
    rounds: int = 0
    winner: Optional[str] = None  # "party" | "enemies" | None (draw/timeout)
    log: List[Dict[str, Any]] = []
    participants: List[Combatant] = []
    summary: str = ""


# --- Story entities -------------------------------------------------------
class Story(BaseModel):
    genre: str
    persona: str
    setting: str
    theme: str
    narrative_style: str


class Faction(BaseModel):
    name: str
    description: str = ""
    members: List[str] = []
    state: FactionState = FactionState.NORMAL


class Mission(BaseModel):
    name: str
    description: str = ""
    phase: MissionPhase = MissionPhase.BRIEFING


class Character(BaseModel):
    name: str
    backstory: str = ""
    faction: Optional[Faction] = None
    goals: str = ""
    style: str = ""
    risk_tolerance: str = "medium"
    creativity: str = "medium"

    is_pilot: bool = False
    state: CharacterState = CharacterState.ALIVE
    pilot_state: Optional[PilotState] = None
    combat: Optional[CombatStats] = None


class Place(BaseModel):
    name: str
    description: str = ""
    location: str = ""
    state: PlaceState = PlaceState.NORMAL


class World(BaseModel):
    name: str
    description: str = ""
    state: WorldState = WorldState.NORMAL


class Object(BaseModel):
    name: str
    description: str = ""
    location: str = ""
    is_vehicle: bool = False
    state: ObjectState = ObjectState.OPERATIONAL
    vehicle_state: Optional[VehicleState] = None


class Arc(BaseModel):
    name: str
    description: str = ""
    phase: ArcPhase = ArcPhase.BUILD


class Event(BaseModel):
    name: str
    description: str = ""
    outcomes: str = ""
    turn: int = 0
    location: Optional[Place] = None
    arc: Optional[Arc] = None
    characters_involved: List[Tuple[Character, str]] = []
    objects_involved: List[Tuple[Object, str]] = []


# --- Multi-agent swarm (coordinators -> sub-agents -> merge) --------------
class AgentConfig(BaseModel):
    """A coordinator's instruction to spawn one sub-agent (a place or a character)."""
    name: str
    focus: str = ""  # what this sub-agent should reason about this turn


class PlaceUpdateProposal(BaseModel):
    """A Place Agent's proposal for what changes at one location this turn."""
    name: str = ""
    summary: str = ""               # what is happening at this location
    place: Optional[Place] = None   # optional proposed place-state change


class CharacterActionProposal(BaseModel):
    """A Character Agent's proposal for how one NPC reacts this turn."""
    name: str = ""
    visible_action: str = ""
    dialogue: str = ""
    proposed_state: Optional[CharacterState] = None  # if the NPC's condition changes
    summary: str = ""


class StateUpdates(BaseModel):
    """Structured state changes proposed by the Game Master and committed by the
    State Extractor. Lives here (not in the master node) so both nodes share it."""
    events: List[Event] = Field(default_factory=list, description="Events that occurred this turn")
    new_mission_flag: bool = Field(False, description="True if a brand-new mission begins this turn")
    updates_mission: Optional[Mission] = Field(None, description="Current/updated mission")
    updates_world: Optional[World] = Field(None, description="World update, if any")
    updates_characters: List[Character] = Field(default_factory=list, description="Changed characters")
    updates_places: List[Place] = Field(default_factory=list, description="Changed places")
    updates_factions: List[Faction] = Field(default_factory=list, description="Changed factions")
    updates_objects: List[Object] = Field(default_factory=list, description="Changed objects")
    request_encounter: bool = Field(False, description="True if a dice-resolved battle should run")
    encounter: Optional[Encounter] = Field(None, description="Combatants for the battle, if requested")


# --- The shared graph state ----------------------------------------------
class State(BaseModel):
    # Turn I/O
    user_in: str = ""
    user_out: str = ""              # final, edited prose shown to the player
    is_valid: bool = True
    validation_note: str = ""
    intend: str = ""
    intend_description: str = ""
    is_active_intend: bool = False
    character_action_target: Optional[str] = None
    character_speech: Optional[str] = None

    turn: int = 0

    # Mode / session
    autonomous: bool = False
    thread_id: str = "session"
    game_over: bool = False
    suggested_actions: List[str] = []

    # World model
    story: Optional[Story] = None
    world: Optional[World] = None
    current_arc: Optional[Arc] = None
    current_mission: Optional[Mission] = None
    player: Optional[Character] = None

    arcs: List[Arc] = []
    missions: List[Mission] = []
    factions: List[Faction] = []
    characters: List[Character] = []
    places: List[Place] = []
    objects: List[Object] = []
    events: List[Event] = []

    narrative: List[str] = []

    # Knowledge-base continuity context for this turn
    kb_context: str = ""

    # Combat (set by the master, resolved by the battle node)
    encounter: Optional[Encounter] = None
    battle_result: Optional[BattleResult] = None

    # Novel mode / pacing
    novel_enabled: bool = False
    novel_progress: float = 0.0
    novel_paragraph_count: int = 0
    novel_target_paragraphs: int = 80
    arc_phase_label: str = "Setup"
    should_end: bool = False

    # --- Multi-agent swarm (World/Characters coordinators + sub-agents) ----
    place_configs: List[AgentConfig] = []
    character_configs: List[AgentConfig] = []
    place_proposals: List[PlaceUpdateProposal] = []
    character_proposals: List[CharacterActionProposal] = []
    coordination_summary: str = ""          # merged report fed to the Game Master
    coordination_valid: bool = True
    coordination_errors: str = ""
    coordination_retries: int = 0

    # --- GM / State Extractor split ----------------------------------------
    # The Game Master proposes; the State Extractor commits these to the world.
    proposed_updates: Optional[StateUpdates] = None

    # --- Editor <-> Narrator self-correction loop --------------------------
    editor_feedback: str = ""
    editor_retries: int = 0
