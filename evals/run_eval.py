from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import chromadb
from chromadb.utils import embedding_functions
import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    evals = _load_yaml(repo_root / "evals" / "queries.yaml")
    tests = evals.get("tests", [])
    if not tests:
        raise SystemExit("No tests found in evals/queries.yaml")

    persist_dir = Path(os.environ.get("CHROMA_PERSIST_DIR", str(repo_root / ".chroma")))
    collection_name = os.environ.get("CHROMA_COLLECTION", "agentic_rag")
    embedding_model = os.environ.get("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    top_k = int(os.environ.get("TOP_K", "5"))
    visibility = os.environ.get("VISIBILITY")

    client = chromadb.PersistentClient(path=str(persist_dir))
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=embedding_model)
    collection = client.get_or_create_collection(name=collection_name, embedding_function=ef)

    failed = 0
    for t in tests:
        q = t["query"]
        expect_any = set(t.get("expect_source_ids_any", []))
        where = {"visibility": visibility} if visibility else None
        res = collection.query(query_texts=[q], n_results=top_k, where=where)
        metas = (res.get("metadatas", [[]])[0]) or []
        found = {m.get("source_id") for m in metas if m}
        ok = bool(found & expect_any) if expect_any else True
        status = "OK" if ok else "FAIL"
        print(f"{status} {t['id']} found={sorted(found)} expect_any={sorted(expect_any)}")
        if not ok:
            failed += 1

    if failed:
        raise SystemExit(f"{failed} eval(s) failed")


if __name__ == "__main__":
    main()

