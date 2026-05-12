from __future__ import annotations

import os
import tarfile
from pathlib import Path


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    persist_dir = Path(os.environ.get("CHROMA_PERSIST_DIR", str(repo_root / ".chroma")))
    archive = os.environ.get("ARCHIVE")
    if not archive:
        raise SystemExit("Set ARCHIVE=/path/to/chroma_backup.tar.gz")

    archive_path = Path(archive).expanduser().resolve()
    if not archive_path.exists():
        raise SystemExit(f"Archive not found: {archive_path}")

    if persist_dir.exists():
        raise SystemExit(f"Refusing to overwrite existing {persist_dir}. Move it aside first.")

    with tarfile.open(archive_path, "r:gz") as tar:
        tar.extractall(path=repo_root)

    restored = repo_root / persist_dir.name
    if not restored.exists():
        raise SystemExit("Restore failed: expected .chroma folder was not restored.")

    print(f"Restored index to: {restored}")


if __name__ == "__main__":
    main()

