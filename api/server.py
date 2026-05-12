from __future__ import annotations

import os
import threading
import subprocess
from pathlib import Path
from typing import Any

import uvicorn
import yaml
from fastapi import BackgroundTasks, FastAPI, File, Header, HTTPException, UploadFile
from pypdf import PdfReader


app = FastAPI(title="agentic-rag", version="1.0")

_lock = threading.Lock()


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _require_api_key(x_api_key: str | None) -> None:
    expected = os.environ.get("RAG_API_KEY")
    if not expected:
        raise HTTPException(status_code=500, detail="RAG_API_KEY is not configured")
    if not x_api_key or x_api_key != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")


def _load_registry() -> dict[str, Any]:
    root = _repo_root()
    path = root / "registry.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _write_registry(registry: dict[str, Any]) -> None:
    root = _repo_root()
    path = root / "registry.yaml"
    path.write_text(yaml.safe_dump(registry, sort_keys=False, allow_unicode=True), encoding="utf-8")


def _max_upload_bytes() -> int:
    mb = int(os.environ.get("MAX_UPLOAD_MB", "10"))
    return mb * 1024 * 1024


def _extract_text_from_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    parts: list[str] = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n".join(parts).strip()


def _normalize_filename(name: str) -> str:
    keep = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._- "
    cleaned = "".join(c for c in name if c in keep).strip()
    return cleaned or "document.txt"


def _save_upload(source_id: str, upload: UploadFile) -> Path:
    root = _repo_root()
    uploads_dir = root / "sources" / source_id / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)

    filename = _normalize_filename(upload.filename or "document.txt")
    out_path = uploads_dir / filename

    data = upload.file.read()
    if len(data) > _max_upload_bytes():
        raise HTTPException(status_code=413, detail="File too large")

    out_path.write_bytes(data)

    # If it's a PDF, also write a text-extracted companion for ingestion.
    if out_path.suffix.lower() == ".pdf":
        text = _extract_text_from_pdf(out_path)
        txt_path = out_path.with_suffix(".pdf.txt")
        txt_path.write_text(text, encoding="utf-8")
        return txt_path

    return out_path


def _registry_add_path(registry: dict[str, Any], source_id: str, rel_path: str) -> None:
    sources: dict[str, Any] = registry.setdefault("sources", {})
    if source_id not in sources:
        sources[source_id] = {
            "description": f"{source_id} (uploaded)",
            "type": "file",
            "paths": [],
            "ingestion_profile": "default_text",
            "visibility": "internal",
        }
    src = sources[source_id]
    src.setdefault("paths", [])
    if rel_path not in src["paths"]:
        src["paths"].append(rel_path)
    # Ensure type=file if it has local paths
    if src.get("type") == "placeholder":
        src["type"] = "file"


def _run_ingest() -> None:
    root = _repo_root()
    subprocess.run(["python", str(root / "pipelines" / "ingest.py")], check=False)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/sources")
def list_sources(x_api_key: str | None = Header(default=None)) -> dict[str, Any]:
    _require_api_key(x_api_key)
    registry = _load_registry()
    return {"version": registry.get("version", 1), "sources": list((registry.get("sources") or {}).keys())}


@app.post("/sources/{source_id}/documents")
def upload_document(
    source_id: str,
    background: BackgroundTasks,
    file: UploadFile = File(...),
    x_api_key: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_api_key(x_api_key)
    with _lock:
        saved_path = _save_upload(source_id, file)
        root = _repo_root()
        rel_path = str(saved_path.relative_to(root)).replace("\\", "/")
        registry = _load_registry()
        _registry_add_path(registry, source_id, rel_path)
        _write_registry(registry)

    # Trigger ingestion async
    background.add_task(_run_ingest)
    return {"ok": True, "source_id": source_id, "path": rel_path, "ingest_triggered": True}


@app.post("/ingest")
def trigger_ingest(background: BackgroundTasks, x_api_key: str | None = Header(default=None)) -> dict[str, Any]:
    _require_api_key(x_api_key)
    background.add_task(_run_ingest)
    return {"ok": True, "ingest_triggered": True}


def main() -> None:
    host = os.environ.get("RAG_HOST", "0.0.0.0")
    port = int(os.environ.get("RAG_PORT", "8088"))
    uvicorn.run(app, host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
