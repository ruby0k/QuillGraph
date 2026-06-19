"""
Quillgraph - Streamlit web UI.

    streamlit run streamlit_app.py

Tabs: Play (interactive), Novel (book view), Debug (raw state).
The story world (persona, factions, characters, tone) is configured in .env;
this UI controls the session: autonomous mode, novel mode, and play input.
"""
import html
from datetime import datetime

import streamlit as st

# Importing app loads .env and compiles the graph.
from app import app, make_config
from Globals import config
from Tools.narrative_io import get_story_path

MAX_HISTORY_BLOCKS = 300

st.set_page_config(page_title="Quillgraph", layout="wide")


def field(state, name, default=None):
    if isinstance(state, dict):
        return state.get(name, default)
    return getattr(state, name, default)


def to_dict(state):
    if isinstance(state, dict):
        return state
    if hasattr(state, "model_dump"):
        try:
            return state.model_dump(mode="json")
        except Exception:
            return {}
    return {}


# --- Session state --------------------------------------------------------
if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"session-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
if "initialized" not in st.session_state:
    st.session_state.initialized = False
    st.session_state.history = []
    st.session_state.last_state = {}
    st.session_state.autonomous = config.get_bool("AUTONOMOUS_MODE", False)
    st.session_state.novel_enabled = config.get_bool("NOVEL_ENABLE", False)


def append_history(text: str):
    if not text:
        return
    st.session_state.history.append(text)
    st.session_state.history = st.session_state.history[-MAX_HISTORY_BLOCKS:]


def run_turn(user_in: str):
    payload = {
        "user_in": user_in,
        "thread_id": st.session_state.thread_id,
        "autonomous": st.session_state.autonomous,
        "novel_enabled": st.session_state.novel_enabled,
    }
    state = app.invoke(payload, config=make_config(st.session_state.thread_id))
    st.session_state.last_state = state
    append_history(field(state, "user_out"))
    return state


def initialize_story():
    if st.session_state.initialized:
        return
    run_turn("__START__")
    st.session_state.initialized = True


# --- Sidebar --------------------------------------------------------------
with st.sidebar:
    st.header("Session")
    new_id = st.text_input("Thread ID", st.session_state.thread_id)
    if new_id != st.session_state.thread_id:
        st.session_state.clear()
        st.session_state.thread_id = new_id
        st.rerun()
    if st.button("New Session"):
        st.session_state.clear()
        st.rerun()

    st.divider()
    st.session_state.autonomous = st.checkbox("Autonomous Mode", st.session_state.autonomous)
    st.session_state.novel_enabled = st.checkbox("Novel Mode (auto-ending)", st.session_state.novel_enabled)

    last = st.session_state.last_state or {}
    if field(last, "novel_enabled"):
        prog = float(field(last, "novel_progress", 0.0) or 0.0)
        st.divider()
        st.write(f"**Novel Progress: {int(prog * 100)}%**")
        st.progress(min(1.0, prog))
        st.write(f"Paragraphs: {field(last, 'novel_paragraph_count', 0)} / "
                 f"{field(last, 'novel_target_paragraphs', 80)}")
        st.write(f"Phase: {field(last, 'arc_phase_label', 'Setup')}")

    try:
        story_path = get_story_path(st.session_state.thread_id)
        if story_path.exists():
            st.download_button("Download Full Story", data=story_path.read_bytes(),
                               file_name=story_path.name, mime="text/plain")
    except Exception:
        pass


# --- Tabs -----------------------------------------------------------------
tab_play, tab_novel, tab_debug = st.tabs(["🎮 Play", "📖 Novel", "🔍 Debug"])

with tab_play:
    if not st.session_state.initialized:
        with st.spinner("Preparing the world..."):
            initialize_story()

    for block in st.session_state.history:
        st.markdown(block)

    if field(st.session_state.last_state, "game_over"):
        st.success("The story has concluded.")
    elif st.session_state.autonomous:
        if st.button("Advance Turn"):
            with st.spinner("The council is writing..."):
                run_turn("__AUTO__")
                st.rerun()
    else:
        suggested = field(st.session_state.last_state, "suggested_actions", []) or []
        if suggested:
            st.write("**Suggested actions** *(or type your own below)*")
            cols = st.columns(len(suggested))
            for i, suggestion in enumerate(suggested):
                with cols[i]:
                    if st.button(suggestion, key=f"sugg_{i}", use_container_width=True):
                        with st.spinner("The council is writing..."):
                            run_turn(suggestion)
                            st.rerun()
            st.divider()
        action = st.chat_input("What do you do?")
        if action:
            with st.spinner("The council is writing..."):
                run_turn(action.strip())
                st.rerun()

with tab_novel:
    novel_text = "\n\n".join(st.session_state.history)
    safe_text = html.escape(novel_text).replace("\n", "<br>")
    st.markdown(
        f"""
        <div style="font-family: Georgia, serif; font-size: 1.2rem; line-height: 1.7;
                    max-width: 820px; margin: auto; text-align: justify;">
            {safe_text}
        </div>
        """,
        unsafe_allow_html=True,
    )

with tab_debug:
    last = st.session_state.last_state
    st.progress(min(1.0, float(field(last, "novel_progress", 0.0) or 0.0)))
    st.json(to_dict(last))
