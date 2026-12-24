from personal_llm.memory.ingest import ingest_text
from personal_llm.rag.pipeline import NOT_IN_MEMORY, ask
from personal_llm.router.schemas import Completion, VerifiedCompletion


def test_ask_returns_grounded_answer_with_sources(store, vectors, router):
    ingest_text(
        store, vectors, router,
        text="Zaid is building Personal LLM, a local-first memory engine.",
        doc_id="doc-1", source="notes.md", extract_kg=False,
    )

    answer = ask(store, vectors, router, "What is Zaid building?")

    assert answer.grounded is True
    assert answer.text == router.canned_text
    assert len(answer.sources) >= 1
    assert answer.sources[0].source == "notes.md"


def test_ask_returns_not_in_memory_for_unrelated_question(store, vectors, router):
    ingest_text(
        store, vectors, router,
        text="Zaid is building Personal LLM.",
        doc_id="doc-1", source="notes.md", extract_kg=False,
    )

    answer = ask(store, vectors, router, "boiling point tungsten vacuum experiment reading")

    assert answer.grounded is False
    assert answer.text == NOT_IN_MEMORY
    assert answer.sources == []


def test_ask_on_empty_memory_returns_not_in_memory(store, vectors, router):
    answer = ask(store, vectors, router, "anything at all")

    assert answer.grounded is False
    assert answer.text == NOT_IN_MEMORY


def test_ask_verify_false_never_calls_verification(store, vectors, router):
    ingest_text(store, vectors, router, text="Zaid likes Python.", doc_id="doc-1", source="notes.md", extract_kg=False)

    answer = ask(store, vectors, router, "what does Zaid like?", verify=False)

    assert answer.disagreement is False
    assert answer.alternate_texts == []


def test_ask_verify_true_surfaces_disagreement(store, vectors, router):
    ingest_text(store, vectors, router, text="Zaid likes Python.", doc_id="doc-1", source="notes.md", extract_kg=False)
    router.verify_result = VerifiedCompletion(
        primary=Completion(text="Python", parsed=None, provider="fake-a", model="a"),
        alternates=[Completion(text="Rust", parsed=None, provider="fake-b", model="b")],
        agreement_scores=[0.1],
        disagreement=True,
    )

    answer = ask(store, vectors, router, "what does Zaid like?", verify=True)

    assert answer.text == "Python"
    assert answer.disagreement is True
    assert answer.alternate_texts == ["Rust"]


def test_ask_answers_when_a_fresh_unrelated_note_ranks_above_the_old_answer(store, vectors, router):
    """Rank mixes in importance and recency, so the most similar chunk is not always the first one."""
    ingest_text(
        store, vectors, router,
        text="passport renewal reference number is stored inside the blue folder",
        doc_id="doc-old", source="passport.md", extract_kg=False,
    )
    ingest_text(store, vectors, router, text="buy oat milk", doc_id="doc-new", source="shopping.md", extract_kg=False)
    with store._connect() as conn:
        conn.execute("UPDATE memories SET created_at = '2020-01-01T00:00:00+00:00', importance = 0.1 WHERE source = 'passport.md'")
        conn.execute("UPDATE memories SET importance = 1.0 WHERE source = 'shopping.md'")

    answer = ask(store, vectors, router, "where is my passport number kept")

    assert answer.sources[0].source == "shopping.md", "the unrelated note must rank first for this to test anything"
    assert answer.grounded is True
    assert "passport.md" in [s.source for s in answer.sources]
