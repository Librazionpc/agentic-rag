from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import chromadb
from chromadb.utils import embedding_functions
import yaml


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    text: str
    metadata: dict[str, Any]


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _chunk_by_paragraph(text: str, max_chars: int, overlap_chars: int) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    def flush() -> None:
        nonlocal current, current_len
        if not current:
            return
        chunk = "\n\n".join(current).strip()
        if chunk:
            chunks.append(chunk)
        current = []
        current_len = 0

    for p in paragraphs:
        p_len = len(p)
        # If a single paragraph is huge, split it hard.
        if p_len > max_chars:
            flush()
            start = 0
            while start < p_len:
                end = min(start + max_chars, p_len)
                chunks.append(p[start:end].strip())
                start = max(0, end - overlap_chars)
            continue

        if current_len + p_len + (2 if current else 0) <= max_chars:
            current.append(p)
            current_len += p_len + (2 if current_len else 0)
        else:
            flush()
            current.append(p)
            current_len = p_len

    flush()

    # Apply overlap at chunk boundary by carrying tail chars
    if overlap_chars <= 0 or len(chunks) <= 1:
        return chunks
    overlapped: list[str] = [chunks[0]]
    for chunk in chunks[1:]:
        prev_tail = overlapped[-1][-overlap_chars:]
        overlapped.append((prev_tail + "\n" + chunk).strip())
    return overlapped


def _hash_id(*parts: str) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode("utf-8"))
        h.update(b"\0")
    return h.hexdigest()


def _iter_source_paths(source_def: dict[str, Any], repo_root: Path) -> Iterable[Path]:
    for p in source_def.get("paths", []):
        yield (repo_root / p).resolve()


def _build_chunks_for_file(source_id: str, path: Path, profile: dict[str, Any]) -> list[Chunk]:
    text = _normalize_text(path.read_text(encoding="utf-8", errors="replace"))
    chunking = profile.get("chunking", {})
    max_chars = int(chunking.get("max_chars", 1800))
    overlap_chars = int(chunking.get("overlap_chars", 200))
    chunks = _chunk_by_paragraph(text, max_chars=max_chars, overlap_chars=overlap_chars)

    out: list[Chunk] = []
    for idx, chunk_text in enumerate(chunks):
        chunk_id = _hash_id(source_id, str(path), str(idx), chunk_text[:200])
        out.append(
            Chunk(
                chunk_id=chunk_id,
                text=chunk_text,
                metadata={
                    "source_id": source_id,
                    "path": str(path),
                    "chunk_index": idx,
                },
            )
        )
    return out


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    registry = _load_yaml(repo_root / "registry.yaml")
    profiles = _load_yaml(repo_root / "ingestion_profiles.yaml")
    profile_defs = profiles.get("profiles", {})

    persist_dir = Path(os.environ.get("CHROMA_PERSIST_DIR", str(repo_root / ".chroma")))
    collection_name = os.environ.get("CHROMA_COLLECTION", "agentic_rag")
    embedding_model = os.environ.get("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

    client = chromadb.PersistentClient(path=str(persist_dir))
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=embedding_model)
    collection = client.get_or_create_collection(name=collection_name, embedding_function=ef)

    total_added = 0
    sources: dict[str, Any] = registry.get("sources", {})
    for source_id, source_def in sources.items():
        ingestion_profile_id = source_def.get("ingestion_profile", "default_text")
        profile = profile_defs.get(ingestion_profile_id, profile_defs.get("default_text", {}))

        for path in _iter_source_paths(source_def, repo_root):
            if not path.exists():
                print(f"[skip] missing path for {source_id}: {path}")
                continue
            chunks = _build_chunks_for_file(source_id, path, profile)
            if not chunks:
                continue
            ids = [c.chunk_id for c in chunks]
            docs = [c.text for c in chunks]
            visibility = source_def.get("visibility", "internal")
            metas = [{**c.metadata, "visibility": visibility} for c in chunks]
            collection.upsert(ids=ids, documents=docs, metadatas=metas)
            total_added += len(chunks)
            print(f"[ok] {source_id}: {path.name} -> {len(chunks)} chunks")

    build_dir = repo_root / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    (build_dir / "manifest.txt").write_text(
        f"collection={collection_name}\npersist_dir={persist_dir}\nembedding_model={embedding_model}\nchunks_upserted={total_added}\n",
        encoding="utf-8",
    )
    print(f"Done. Upserted {total_added} chunks into collection '{collection_name}'.")


if __name__ == "__main__":
    main()
