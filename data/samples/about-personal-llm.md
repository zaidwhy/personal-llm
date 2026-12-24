# About Personal LLM

Personal LLM is a local-first personal memory and RAG engine built by Zaid Ali Syed.
Three of his other projects use it instead of rebuilding those parts: second-brain imports
its memory and retrieval, dreamos-command-bar calls its HTTP API, and github-pr-agent
imports only its model router.

The v0.1 milestone is called the "Memory + RAG spine": ingest notes and documents,
store them as chunks and embeddings, and answer questions with cited, grounded
answers instead of hallucinating.

The engine uses a hybrid model router: local embeddings via sentence-transformers
for free, offline semantic search, and Gemini's free tier (or an optional local
Ollama model) for generating answers.
