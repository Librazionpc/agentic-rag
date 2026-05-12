from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def main() -> None:
    rag_root = Path(__file__).resolve().parents[1]
    registry = _load_yaml(rag_root / "registry.yaml")
    mapping = _load_yaml(rag_root / "skills_mapping.yaml")

    sources: dict[str, Any] = registry.get("sources", {}) or {}
    if not sources:
        raise SystemExit("registry.yaml has no sources.")

    ingestion_profiles = _load_yaml(rag_root / "ingestion_profiles.yaml").get("profiles", {}) or {}
    if not ingestion_profiles:
        raise SystemExit("ingestion_profiles.yaml has no profiles.")

    errors: list[str] = []

    # Validate sources
    for sid, sdef in sources.items():
        profile = sdef.get("ingestion_profile")
        if profile not in ingestion_profiles:
            errors.append(f"{sid}: unknown ingestion_profile '{profile}'")
        vis = sdef.get("visibility")
        if vis not in ("public", "internal"):
            errors.append(f"{sid}: invalid visibility '{vis}' (use public/internal)")
        paths = sdef.get("paths", [])
        stype = sdef.get("type")
        if stype == "file":
            if not paths:
                errors.append(f"{sid}: type=file but paths is empty")
        for p in paths:
            full = (rag_root / p).resolve()
            if not full.exists():
                errors.append(f"{sid}: missing path {p}")

    # Validate mapping
    agents_map: dict[str, Any] = mapping.get("agents", {}) or {}
    if not agents_map:
        errors.append("skills_mapping.yaml has no agents mapping")
    for aid, conf in agents_map.items():
        for sid in conf.get("sources", []) or []:
            if sid not in sources:
                errors.append(f"{aid}: unknown source id '{sid}' in skills_mapping.yaml")

    if errors:
        for e in errors:
            print("[error]", e, file=sys.stderr)
        raise SystemExit(1)

    print("OK: registry.yaml + skills_mapping.yaml validated.")


if __name__ == "__main__":
    main()

