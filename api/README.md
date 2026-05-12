# API

Simple upload + ingestion API for `agentic-rag`.

This API:
- uploads documents into `sources/<source_id>/uploads/`
- updates `registry.yaml` paths automatically
- triggers ingestion into ChromaDB

Security:
- require `RAG_API_KEY` (sent as `x-api-key` header)

