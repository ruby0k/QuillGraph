"""
Quillgraph - interactive CLI.

The Game Master makes the first move: on start or /reset an opening scene is
narrated automatically. Then you type actions, or flip on autonomous mode and let
the engine play itself.

Commands:
  /help                 Show this help
  /quit | /exit         Exit
  /thread <id>          Switch to a session/thread id
  /reset                Start a fresh session
  /auto on|off          Toggle autonomous mode (the engine plays the protagonist)
  /inject party|location|lore <text>   Seed the knowledge base mid-game
"""
from __future__ import annotations

import time
from datetime import datetime

from app import app, make_config
from Globals import config
from Tools.narrative_io import get_story_path
from Tools.knowledge_base import inject_starting_conditions


def field(state, name, default=None):
    """Read a field whether invoke() returns a dict or a State model."""
    if isinstance(state, dict):
        return state.get(name, default)
    return getattr(state, name, default)


def _print_help() -> None:
    print(__doc__)


def _banner(thread_id: str) -> None:
    print("\n=== Quillgraph ===")
    print(f"Session: {thread_id}")
    path = get_story_path(thread_id)
    if path.exists() and path.stat().st_size > 0:
        print(f"Resuming story: {path}")
    else:
        print(f"New story: {path}")
    print("Type '/help' for commands.\n")


def _print_progress(state) -> None:
    if not field(state, "novel_enabled"):
        return
    prog = field(state, "novel_progress", 0.0)
    pars = field(state, "novel_paragraph_count", 0)
    target = field(state, "novel_target_paragraphs", 80)
    phase = field(state, "arc_phase_label", "Setup")
    print(f"[Novel] {int(prog * 100)}% | Phase: {phase} | Paragraphs: {pars}/{target}")


def _turn(payload: dict, cfg: dict):
    """Invoke the graph and print the result; returns the final state."""
    try:
        state = app.invoke(payload, config=cfg)
    except Exception as e:
        print(f"[Error] {e}")
        return None
    out = field(state, "user_out") or ""
    if out:
        print("\n" + out + "\n")
        _print_progress(state)
    else:
        print("[No response produced]")
    return state


def main() -> None:
    thread_id = config.get_str("DEFAULT_THREAD_ID", f"session-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
    cfg = make_config(thread_id)
    autonomous = config.get_bool("AUTONOMOUS_MODE", False)
    _banner(thread_id)

    # Opening move: the GM sets the scene.
    state = _turn({"user_in": "__START__", "thread_id": thread_id, "autonomous": autonomous}, cfg)
    if state is not None and field(state, "game_over"):
        print("[Session complete] The story has concluded.")
        return

    while True:
        try:
            user_in = "__AUTO__" if autonomous else input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        if not user_in:
            continue

        if user_in.startswith("/") and not autonomous:
            parts = user_in.split()
            cmd = parts[0].lower()
            if cmd in ("/quit", "/exit"):
                print("Goodbye.")
                break
            if cmd == "/help":
                _print_help()
                continue
            if cmd == "/thread" and len(parts) >= 2:
                thread_id = " ".join(parts[1:])
                cfg = make_config(thread_id)
                print(f"Switched to thread: {thread_id}")
                continue
            if cmd == "/reset":
                thread_id = f"session-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                cfg = make_config(thread_id)
                print(f"New session: {thread_id}")
                _turn({"user_in": "__START__", "thread_id": thread_id, "autonomous": autonomous}, cfg)
                continue
            if cmd == "/auto" and len(parts) >= 2:
                autonomous = parts[1].strip().lower() in {"on", "true", "1", "yes"}
                print(f"Autonomous mode: {'ON' if autonomous else 'OFF'}")
                continue
            if cmd == "/inject" and len(parts) >= 3:
                category, text = parts[1].lower(), " ".join(parts[2:])
                kwargs = {"party": text} if category == "party" else \
                         {"location": text} if category == "location" else \
                         {"lore": text} if category == "lore" else None
                if kwargs is None:
                    print("Usage: /inject party|location|lore <text>")
                else:
                    inject_starting_conditions(**kwargs)
                    print(f"Injected {category}: {text}")
                continue
            print("Unknown command. Type /help for options.")
            continue

        state = _turn({"user_in": user_in, "thread_id": thread_id, "autonomous": autonomous}, cfg)
        if state is None:
            if autonomous:
                time.sleep(1.0)
            continue

        if field(state, "game_over"):
            print("=== THE END ===")
            print(f"Your full story is saved to: {get_story_path(thread_id)}")
            break

        if autonomous:
            time.sleep(1.0)


if __name__ == "__main__":
    main()
