"""GA-8A Federation — deterministic query federation across repos."""
from __future__ import annotations
from typing import Any, Callable


def federated_search(
    query: str,
    repo_memories: dict[str, Any],
    top_n: int = 20,
    query_func: Callable[[Any, str, int], tuple[Any, ...]] | None = None,
) -> tuple[Any, ...]:
    """Federate search across all repository memories. Rank by confidence."""
    all_results: list[Any] = []
    for repo_id, memory in repo_memories.items():
        try:
            if query_func:
                results = query_func(memory, query, top_n)
            elif hasattr(memory, "knowledge_reuse"):
                results = memory.knowledge_reuse(query, top_n=top_n)
            else:
                continue
            for r in results:
                all_results.append((r, repo_id))
        except Exception:
            continue
    all_results.sort(
        key=lambda x: (
            -getattr(x[0], "confidence", 0.0) if hasattr(x[0], "confidence") else 0.0,
            x[1],
        ),
    )
    return tuple(r[0] for r in all_results[:top_n])


def federated_entity_lookup(
    entity_id: str,
    repo_memories: dict[str, Any],
) -> tuple[Any | None, str | None]:
    """Look up an entity across all repos. Returns (entity, repo_id)."""
    for repo_id, memory in repo_memories.items():
        entity = memory.entity(entity_id)
        if entity is not None:
            return entity, repo_id
    return None, None