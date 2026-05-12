# Production checklist (agentic-rag)

## 1) Validate config
- Run `python pipelines/validate.py`
- Ensure all `type: file` sources have real files and paths exist
- Ensure visibility is set (`public` or `internal`) for every source

## 2) Ingest + backup
- `python pipelines/ingest.py`
- `python pipelines/backup_index.py`

## 3) Evaluate retrieval
- `python evals/run_eval.py`
- Add more tests in `evals/queries.yaml` (aim for 20–50+ per domain)

## 4) Access control
- Ensure MCP/runtime enforces visibility filters:
  - FAQ should query `VISIBILITY=public` sources by default
  - Compliance/Fraud may query `internal` as allowed by policy

## 4.1 Upload API security
- Set `RAG_API_KEY` and require it on all requests.
- Set `MAX_UPLOAD_MB` appropriate to your environment.
- Restrict network access to this API (internal VPC / firewall).

## 5) Ops/rollbacks
- Keep backups in `backups/`
- Restore: `ARCHIVE=backups/<file>.tar.gz python pipelines/restore_index.py`
