.PHONY: validate ingest sync eval backup

validate:
\tpython pipelines/validate.py

ingest:
\tpython pipelines/ingest.py

sync:
\tpython pipelines/sync_skills.py

eval:
\tpython evals/run_eval.py

backup:
\tpython pipelines/backup_index.py

