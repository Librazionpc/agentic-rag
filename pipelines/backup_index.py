from __future__ import annotations

import os
import tarfile
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    persist_dir = Path(os.environ.get("CHROMA_PERSIST_DIR", str(repo_root / ".chroma")))
    backups_dir = repo_root / "backups"
    backups_dir.mkdir(parents=True, exist_ok=True)

    if not persist_dir.exists():
        raise SystemExit(f"No Chroma persist dir found at {persist_dir}. Run ingest first.")

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = backups_dir / f"chroma_{ts}.tar.gz"

    with tarfile.open(out, "w:gz") as tar:
        tar.add(persist_dir, arcname=persist_dir.name)

    print(f"Backup written: {out}")


if __name__ == "__main__":
    main()

