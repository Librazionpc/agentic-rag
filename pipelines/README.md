# Pipelines

Implement ingestion pipelines here (chunk → embed → index).

Recommended pipeline responsibilities:
- load sources from `registry.yaml`
- validate paths exist
- normalize text
- chunk with `ingestion_profiles.yaml`
- embed + upsert to vector store
- produce `build/manifest.json` for traceability

