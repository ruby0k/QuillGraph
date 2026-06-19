from Tools.dice import roll
from Tools.knowledge_base import (
    KnowledgeBase, get_kb, init_knowledge_base, inject_starting_conditions,
)
from Tools.narrative_io import (
    get_story_path, append_paragraph, write_header_if_new, count_paragraphs,
    append_heading, append_end_marker, read_tail,
)
from Tools.interactions_logger import log_interaction, get_log_path

__all__ = [
    "roll",
    "KnowledgeBase", "get_kb", "init_knowledge_base", "inject_starting_conditions",
    "get_story_path", "append_paragraph", "write_header_if_new", "count_paragraphs",
    "append_heading", "append_end_marker", "read_tail",
    "log_interaction", "get_log_path",
]
