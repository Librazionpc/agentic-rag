from __future__ import annotations

import os
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    persist_dir = Path(os.environ.get("CHROMA_PERSIST_DIR", str(repo_root / ".chroma")))
    collection_name = os.environ.get("CHROMA_COLLECTION", "agentic_rag")
    embedding_model = os.environ.get("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    query = os.environ.get("QUERY")
    if not query:
        raise SystemExit("Set QUERY='your question' to run a query.")
    top_k = int(os.environ.get("TOP_K", "5"))
    visibility = os.environ.get("VISIBILITY")

    client = chromadb.PersistentClient(path=str(persist_dir))
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=embedding_model)
    collection = client.get_or_create_collection(name=collection_name, embedding_function=ef)
    where = {"visibility": visibility} if visibility else None
    res = collection.query(query_texts=[query], n_results=top_k, where=where)

    ids = res.get("ids", [[]])[0]
    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]

    for i, (cid, doc, meta) in enumerate(zip(ids, docs, metas), start=1):
        source_id = (meta or {}).get("source_id", "unknown")
        path = (meta or {}).get("path", "unknown")
        print(f"\n#{i} id={cid}\nsource={source_id}\npath={path}\n---\n{(doc or '')[:800]}")


if __name__ == "__main__":
    main()
