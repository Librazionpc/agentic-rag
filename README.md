# agentic-rag

Knowledge + retrieval repo for the agentic system.

This repo is responsible for:
- storing/curating knowledge sources (policies, SOPs, FAQs, regulatory docs)
- assigning **stable source IDs**
- ingesting content (chunking, embeddings, indexing)
- serving retrieval to MCP/runtime (RAG search)

This repo is **not** where agent prompts/skills live. Skills stay in `agentic-skills/`.

## Quick start (spec-first)
1. Add sources to `sources/` and register them in `registry.yaml`
2. Run the ingestion pipeline (to be implemented in `pipelines/`)
3. Expose retrieval via MCP tool(s) (implemented in `agentic-mcp`)

## Auto-sync to agentic-skills (no manual updates)

This repo can be the single source of truth for retrieval permissions.

Edit:
- `skills_mapping.yaml`

Then run:
- `python pipelines/sync_skills.py`

This will rewrite:
- `../agentic-skills/agents/*/retrieval.yaml`

so you don’t have to manually keep IDs in sync.

## Upload API (prod-friendly)

Run API:
- Option A: `RAG_API_KEY="change-me" python agentic-rag/api/server.py`
- Option B: `RAG_API_KEY="change-me" uvicorn api.server:app --app-dir agentic-rag --host 0.0.0.0 --port 8088`

Upload a document (example):
- `curl -H "x-api-key: $RAG_API_KEY" -F "file=@sources/redtech_support_kb_v1/RedTech Customer Support Knowledge.txt" http://localhost:8088/sources/redtech_support_kb_v1/documents`

Notes:
- Uploads are stored under `sources/<source_id>/uploads/`
- `registry.yaml` is updated automatically
- Ingestion is triggered automatically after upload

## Local ChromaDB (dev/prod-like)

Install deps:
- `pip install -r requirements.txt`

Ingest:
- `python pipelines/ingest.py`

Query (example):
- `QUERY="How long does a refund take?" python pipelines/query.py`

Environment variables:
- `CHROMA_PERSIST_DIR` (default: `.chroma/`)
- `CHROMA_COLLECTION` (default: `agentic_rag`)
- `TOP_K` (default: 5)
- `EMBEDDING_MODEL` (default: `sentence-transformers/all-MiniLM-L6-v2`)
- `VISIBILITY` (optional filter: `public` or `internal`)

## Source IDs
`agentic-skills/agents/*/retrieval.yaml` references source IDs.

Keep IDs stable. If you rename an ID, update:
- `agentic-rag/registry.yaml`
- `agentic-skills/agents/*/retrieval.yaml`
