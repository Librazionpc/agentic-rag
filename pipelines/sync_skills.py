from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _dump_yaml(data: dict[str, Any]) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def main() -> None:
    rag_root = Path(__file__).resolve().parents[1]
    repo_root = rag_root.parent
    skills_root = repo_root / "agentic-skills"

    if not skills_root.exists():
        raise SystemExit(f"Cannot find agentic-skills at: {skills_root}")

    registry = _load_yaml(rag_root / "registry.yaml")
    mapping = _load_yaml(rag_root / "skills_mapping.yaml")

    registry_sources = set((registry.get("sources") or {}).keys())
    agents_map: dict[str, Any] = (mapping.get("agents") or {})
    if not agents_map:
        raise SystemExit("skills_mapping.yaml has no agents mapping.")

    errors: list[str] = []
    updated = 0

    for agent_id, conf in agents_map.items():
        agent_dir = skills_root / "agents" / agent_id
        retrieval_path = agent_dir / "retrieval.yaml"
        if not retrieval_path.exists():
            errors.append(f"Missing agent retrieval.yaml: {retrieval_path}")
            continue

        sources = conf.get("sources") or []
        top_k = conf.get("top_k", 5)
        reranking = conf.get("reranking", True)

        missing = [s for s in sources if s not in registry_sources]
        if missing:
            errors.append(f"{agent_id}: sources not found in agentic-rag/registry.yaml: {missing}")
            continue

        new_doc = {"sources": sources, "top_k": int(top_k), "reranking": bool(reranking)}
        retrieval_path.write_text(_dump_yaml(new_doc), encoding="utf-8")
        updated += 1

    if errors:
        for e in errors:
            print("[error]", e, file=sys.stderr)
        raise SystemExit(1)

    print(f"Synced retrieval.yaml for {updated} agent(s).")


if __name__ == "__main__":
    main()

