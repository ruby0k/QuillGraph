"""
Quillgraph: the compiled LangGraph application.

Full (swarm) pipeline
---------------------
    START -> init -> arc_manager -> (auto_player | input) -> input_validator -> kb
          -> world_coordinator -> place_agents -> char_coordinator -> character_agents
          -> merger -> state_validator
          -> master -> (battle?) -> state_extractor -> narrator -> editor -> finalize -> END

Conditional edges:
- arc_manager      -> Auto Player in autonomous mode, else Input Processor.
- input_validator  -> forward when the action is valid, else back to Input Processor (one safe retry).
- kb               -> the coordinator swarm (SWARM_ENABLED) or straight to the master.
- state_validator  -> the master when the coordination report is consistent, else back to the
                      World Coordinator to regenerate (capped retries = no infinite loop).
- master           -> the battle simulator only when an encounter was requested, else the extractor.
- editor           -> back to the Narrator for a rewrite when it rejects the draft (capped), else finalize.

State persists per ``thread_id`` via an optional SQLite checkpointer.
"""
from __future__ import annotations

from datetime import datetime

# .env MUST be loaded before importing Globals (models read env at import time).
from dotenv import load_dotenv
load_dotenv(verbose=False)

from langgraph.graph import StateGraph, START, END

from Globals import State, config
import Nodes

# Node ids
INIT = "init"
ARC = "arc_manager"
INPUT = "input"
AUTO = "auto_player"
VALIDATE = "input_validator"
KB = "kb"
WORLD_COORD = "world_coordinator"
PLACE_AGENTS = "place_agents"
CHAR_COORD = "char_coordinator"
CHAR_AGENTS = "character_agents"
MERGER = "merger"
STATE_VALIDATE = "state_validator"
MASTER = "master"
BATTLE = "battle"
EXTRACT = "state_extractor"
NARRATOR = "narrator"
EDITOR = "editor"
FINALIZE = "finalize"

SWARM_ENABLED = config.get_bool("SWARM_ENABLED", True)


def _route_player(state: State) -> str:
    return AUTO if state.autonomous else INPUT


def _route_valid(state: State) -> str:
    return KB if state.is_valid else INPUT


def _route_swarm(state: State) -> str:
    return WORLD_COORD if SWARM_ENABLED else MASTER


def _route_coordination(state: State) -> str:
    # The validator forces validity once the retry cap is hit, so this terminates.
    return MASTER if state.coordination_valid else WORLD_COORD


def _route_battle(state: State) -> str:
    return BATTLE if state.encounter is not None else EXTRACT


def _route_editor(state: State) -> str:
    # Editor sets feedback only when it wants a rewrite; cleared once it approves.
    return NARRATOR if state.editor_feedback else FINALIZE


def _build_graph() -> StateGraph:
    graph = StateGraph(State)

    graph.add_node(INIT, Nodes.init_node)
    graph.add_node(ARC, Nodes.am_node)
    graph.add_node(INPUT, Nodes.ip_node)
    graph.add_node(AUTO, Nodes.ap_node)
    graph.add_node(VALIDATE, Nodes.iv_node)
    graph.add_node(KB, Nodes.kb_node)
    graph.add_node(WORLD_COORD, Nodes.wc_node)
    graph.add_node(PLACE_AGENTS, Nodes.place_node)
    graph.add_node(CHAR_COORD, Nodes.cc_node)
    graph.add_node(CHAR_AGENTS, Nodes.char_node)
    graph.add_node(MERGER, Nodes.merger_node)
    graph.add_node(STATE_VALIDATE, Nodes.sv_node)
    graph.add_node(MASTER, Nodes.ms_node)
    graph.add_node(BATTLE, Nodes.battle_node)
    graph.add_node(EXTRACT, Nodes.ex_node)
    graph.add_node(NARRATOR, Nodes.na_node)
    graph.add_node(EDITOR, Nodes.ed_node)
    graph.add_node(FINALIZE, Nodes.finalize_node)

    graph.add_edge(START, INIT)
    graph.add_edge(INIT, ARC)
    graph.add_conditional_edges(ARC, _route_player, {AUTO: AUTO, INPUT: INPUT})
    graph.add_edge(INPUT, VALIDATE)
    graph.add_edge(AUTO, VALIDATE)
    graph.add_conditional_edges(VALIDATE, _route_valid, {KB: KB, INPUT: INPUT})

    # kb -> swarm or straight to the master
    graph.add_conditional_edges(KB, _route_swarm, {WORLD_COORD: WORLD_COORD, MASTER: MASTER})

    # The coordinator swarm (World -> Places -> Characters -> Merge -> Validate)
    graph.add_edge(WORLD_COORD, PLACE_AGENTS)
    graph.add_edge(PLACE_AGENTS, CHAR_COORD)
    graph.add_edge(CHAR_COORD, CHAR_AGENTS)
    graph.add_edge(CHAR_AGENTS, MERGER)
    graph.add_edge(MERGER, STATE_VALIDATE)
    graph.add_conditional_edges(STATE_VALIDATE, _route_coordination,
                                {MASTER: MASTER, WORLD_COORD: WORLD_COORD})

    # Game Master -> (battle?) -> commit -> narrate
    graph.add_conditional_edges(MASTER, _route_battle, {BATTLE: BATTLE, EXTRACT: EXTRACT})
    graph.add_edge(BATTLE, EXTRACT)
    graph.add_edge(EXTRACT, NARRATOR)

    # Narrator <-> Editor self-correction loop, then finalize
    graph.add_edge(NARRATOR, EDITOR)
    graph.add_conditional_edges(EDITOR, _route_editor, {NARRATOR: NARRATOR, FINALIZE: FINALIZE})
    graph.add_edge(FINALIZE, END)
    return graph


def _build_checkpointer():
    """Best-effort SQLite checkpointer; returns None (in-memory) if unavailable."""
    if not config.get_bool("CHECKPOINTER_ENABLED", True):
        return None
    try:
        import sqlite3
        from langgraph.checkpoint.sqlite import SqliteSaver

        uri = config.get_str("CHECKPOINTER_DB_URI", "sqlite:///game_saves.db")
        path = uri.split("///")[-1] if "///" in uri else uri.replace("sqlite:", "") or "game_saves.db"
        conn = sqlite3.connect(path, check_same_thread=False)
        return SqliteSaver(conn)
    except Exception as e:
        print(f"[Quillgraph] Checkpointer disabled ({e}); running without persistence.")
        return None


graph = _build_graph()
app = graph.compile(checkpointer=_build_checkpointer())


def make_config(thread_id: str) -> dict:
    # The swarm + validator/editor retry loops can take many super-steps per turn,
    # so lift LangGraph's default recursion limit (25) well above the worst case.
    return {
        "recursion_limit": config.get_int("RECURSION_LIMIT", 60),
        "configurable": {"thread_id": thread_id},
    }


default_config = make_config(
    config.get_str("DEFAULT_THREAD_ID", f"session-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
)

__all__ = ['app', 'make_config', 'default_config']
