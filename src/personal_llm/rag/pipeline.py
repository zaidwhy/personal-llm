"""Retrieve -> ground -> answer, with an honest "not in memory" path (docs/TDD.md section 3)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from personal_llm.config import get_settings
from personal_llm.memory.retrieve import semantic_search
from personal_llm.memory.store import MemoryStore
from personal_llm.memory.types import MemoryRecord
from personal_llm.memory.vectors import VectorStore
from personal_llm.prompts import load_prompt
from personal_llm.router import Message, ModelRouter
from personal_llm.router.schemas import Completion

NOT_IN_MEMORY = "I don't have anything in memory about that."


class Source(BaseModel):
    doc_id: str
    source: str
    snippet: str


class Answer(BaseModel):
    text: str
    sources: list[Source] = Field(default_factory=list)
    grounded: bool = True
    disagreement: bool = False
    alternate_texts: list[str] = Field(default_factory=list)


def _build_context(chunks) -> str:
    blocks = []
    for i, chunk in enumerate(chunks, 1):
        blocks.append(f"[{i}] (source: {chunk.source})\n{chunk.text}")
    return "\n\n".join(blocks)


def ask(
    store: MemoryStore,
    vectors: VectorStore,
    router: ModelRouter,
    question: str,
    k: int | None = None,
    verify: bool = False,
) -> Answer:
    settings = get_settings()
    chunks = semantic_search(store, vectors, router, question, k=k)

    # chunks are ordered by rank score, so the most similar one can sit below a fresh, important, unrelated one
    top_similarity = max((c.similarity for c in chunks), default=0.0)
    if not chunks or top_similarity < settings.retrieval_min_similarity:
        store.log("system", "ask", {"question": question, "grounded": False})
        return Answer(text=NOT_IN_MEMORY, sources=[], grounded=False)

    context = _build_context(chunks)
    messages = [
        Message(role="system", content=load_prompt("rag_system")),
        Message(role="user", content=f"<context>\n{context}\n</context>\n\nQuestion: {question}"),
    ]

    disagreement = False
    alternate_texts: list[str] = []
    if verify:
        verified = router.complete_with_verification(messages)
        completion: Completion = verified.primary
        disagreement = verified.disagreement
        alternate_texts = [alt.text for alt in verified.alternates]
    else:
        completion = router.complete(messages)

    store.add_memory(
        MemoryRecord(kind="episodic", content=f"Asked: {question}", source="chat", importance=0.4)
    )
    store.log(
        "system",
        "ask",
        {"question": question, "grounded": True, "provider": completion.provider, "verify": verify, "disagreement": disagreement},
    )

    sources = [Source(doc_id=c.doc_id, source=c.source, snippet=c.text[:200]) for c in chunks]
    return Answer(
        text=completion.text, sources=sources, grounded=True, disagreement=disagreement, alternate_texts=alternate_texts
    )
