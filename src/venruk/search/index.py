"""In-memory search index over EngineeringWorkspace aggregates."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from venruk.workspace.models import EngineeringWorkspace


class SearchCategory(str, Enum):
    REVIEW = "review"
    RECOMMENDATIONS = "recommendations"
    FINDINGS = "findings"
    POLICIES = "policies"
    WORKSPACE = "workspace"


@dataclass(frozen=True)
class SearchResult:
    category: SearchCategory
    item_id: str
    title: str
    snippet: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category.value,
            "item_id": self.item_id,
            "title": self.title,
            "snippet": self.snippet,
            "score": self.score,
            "metadata": self.metadata,
        }


class SearchIndex:
    """Framework index — no external search engine required for V1."""

    def __init__(self) -> None:
        self._documents: list[tuple[SearchCategory, str, str, dict[str, Any]]] = []

    def index_workspace(self, workspace: EngineeringWorkspace) -> int:
        self._documents.clear()
        count = 0

        if workspace.review:
            body = workspace.review.to_dict()
            text = _flatten(body)
            self._documents.append(
                (
                    SearchCategory.REVIEW,
                    workspace.review.review_id,
                    f"Review {workspace.review.status.value}",
                    {"text": text, "status": workspace.review.status.value},
                )
            )
            count += 1

        for i, finding in enumerate(workspace.findings):
            fd = _as_dict(finding)
            title = fd.get("title") or fd.get("rule_id") or f"finding-{i}"
            text = _flatten(fd)
            self._documents.append(
                (
                    SearchCategory.FINDINGS,
                    str(fd.get("id") or fd.get("finding_id") or i),
                    str(title),
                    {"text": text, "severity": fd.get("severity", "")},
                )
            )
            count += 1

        for i, rec in enumerate(workspace.recommendations):
            rd = _as_dict(rec)
            title = rd.get("title") or rd.get("recommendation_id") or f"rec-{i}"
            text = _flatten(rd)
            self._documents.append(
                (
                    SearchCategory.RECOMMENDATIONS,
                    str(rd.get("recommendation_id") or i),
                    str(title),
                    {"text": text},
                )
            )
            count += 1

        for i, pol in enumerate(workspace.policy_results):
            pd = _as_dict(pol)
            title = pd.get("policy_id") or pd.get("name") or f"policy-{i}"
            text = _flatten(pd)
            self._documents.append(
                (
                    SearchCategory.POLICIES,
                    str(pd.get("policy_id") or i),
                    str(title),
                    {"text": text},
                )
            )
            count += 1

        ws_text = _flatten(workspace.to_dict())
        self._documents.append(
            (
                SearchCategory.WORKSPACE,
                workspace.workspace_id,
                f"Workspace {workspace.repo_id}",
                {"text": ws_text, "repo_id": workspace.repo_id},
            )
        )
        count += 1
        return count

    def search(
        self,
        query: str,
        *,
        categories: tuple[SearchCategory, ...] | None = None,
        limit: int = 25,
    ) -> list[SearchResult]:
        q = query.strip().lower()
        if not q:
            return []
        allowed = set(categories) if categories else set(SearchCategory)
        results: list[SearchResult] = []
        for cat, item_id, title, meta in self._documents:
            if cat not in allowed:
                continue
            text = meta.get("text", "")
            hay = f"{title} {text}".lower()
            if q not in hay:
                continue
            score = hay.count(q) + (2.0 if q in title.lower() else 0.0)
            snippet = _snippet(text, q)
            results.append(
                SearchResult(
                    category=cat,
                    item_id=item_id,
                    title=title,
                    snippet=snippet,
                    score=score,
                    metadata={k: v for k, v in meta.items() if k != "text"},
                )
            )
        results.sort(key=lambda r: r.score, reverse=True)
        return results[:limit]


def _as_dict(obj: Any) -> dict[str, Any]:
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    if isinstance(obj, dict):
        return obj
    return {"value": str(obj)}


def _flatten(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(f"{k} {_flatten(v)}" for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return " ".join(_flatten(v) for v in value)
    return str(value)


def _snippet(text: str, query: str, width: int = 120) -> str:
    idx = text.lower().find(query)
    if idx < 0:
        return text[:width]
    start = max(0, idx - 40)
    end = min(len(text), idx + width)
    return text[start:end].strip()
