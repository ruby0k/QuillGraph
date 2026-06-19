"""
Optional Chroma-backed knowledge base for long-term lore & continuity.

This is a deliberately lean rewrite of the diploma's much larger KB module. It
degrades gracefully: if Chroma Cloud credentials are absent (or the connection
fails), the KB silently disables itself and every call becomes a safe no-op, so
the core storytelling pipeline runs with or without a vector store.

When enabled, the KB stores short lore/continuity snippets and retrieves the most
relevant ones for the current turn, which the ``kb`` node injects into the master
and narrator prompts.
"""
from __future__ import annotations

import os
from typing import List, Optional


class KnowledgeBase:
    """Process-wide singleton wrapping a Chroma vector store."""

    _instance: Optional["KnowledgeBase"] = None

    def __new__(cls) -> "KnowledgeBase":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        self.enabled = False
        self._store = None
        self._connect()

    def _connect(self) -> None:
        api_key = os.environ.get("CHROMA_API_KEY")
        google_key = os.environ.get("GOOGLE_API_KEY")
        if not api_key or not google_key:
            # No Chroma configured -> KB stays disabled (no-op mode).
            return
        try:
            from pydantic import SecretStr
            from langchain_chroma import Chroma
            from langchain_google_genai import GoogleGenerativeAIEmbeddings

            embeddings = GoogleGenerativeAIEmbeddings(
                model=os.environ.get("EMBEDDING_MODEL", "models/gemini-embedding-001"),
                google_api_key=SecretStr(google_key),
            )
            self._store = Chroma(
                chroma_cloud_api_key=api_key,
                tenant=os.environ["CHROMA_TENANT"],
                database=os.environ.get("CHROMA_DATABASE", "Main"),
                collection_name=os.environ.get("CHROMA_COLLECTION", "kbase"),
                embedding_function=embeddings,
            )
            self.enabled = True
        except Exception as e:  # pragma: no cover - depends on external service
            print(f"[KB] Chroma unavailable, running without a knowledge base ({e}).")
            self.enabled = False
            self._store = None

    def add(self, text: str, metadata: Optional[dict] = None) -> None:
        if not self.enabled or not text or not text.strip():
            return
        try:
            self._store.add_texts([text.strip()], metadatas=[metadata or {}])
        except Exception:
            pass

    def query(self, query_str: str, k: int = 4) -> List[str]:
        if not self.enabled or not query_str or not query_str.strip():
            return []
        try:
            docs = self._store.similarity_search(query_str, k=k)
            return [d.page_content for d in docs]
        except Exception:
            return []


def get_kb() -> KnowledgeBase:
    return KnowledgeBase()


def init_knowledge_base() -> KnowledgeBase:
    """Initialise the KB and seed it with any starting lore from the environment."""
    kb = KnowledgeBase()
    if kb.enabled:
        for key in ("STARTING_LORE", "WORLD_LORE", "CHARACTER_LORE"):
            value = os.environ.get(key)
            if value:
                kb.add(value, {"kind": "starting_lore", "source": key})
    return kb


def inject_starting_conditions(party: str = "", location: str = "", lore: str = "") -> None:
    """Inject ad-hoc starting conditions into the KB (used by the CLI /inject command)."""
    kb = KnowledgeBase()
    if party:
        kb.add(party, {"kind": "party"})
    if location:
        kb.add(location, {"kind": "location"})
    if lore:
        kb.add(lore, {"kind": "lore"})


__all__ = ["KnowledgeBase", "get_kb", "init_knowledge_base", "inject_starting_conditions"]
