"""FND3 — RFC 9457 Problem Details for API errors."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

PROBLEM_BASE = "https://venruk.com/errors"


@dataclass(frozen=True)
class ProblemDetail:
    type: str
    title: str
    status: int
    detail: str
    instance: str | None = None
    retry_after: int | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "type": self.type,
            "title": self.title,
            "status": self.status,
            "detail": self.detail,
        }
        if self.instance is not None:
            payload["instance"] = self.instance
        if self.retry_after is not None:
            payload["retry_after"] = self.retry_after
        return payload


def problem(
    error_code: str,
    *,
    title: str,
    status: int,
    detail: str,
    instance: str | None = None,
    retry_after: int | None = None,
) -> ProblemDetail:
    return ProblemDetail(
        type=f"{PROBLEM_BASE}/{error_code}",
        title=title,
        status=status,
        detail=detail,
        instance=instance,
        retry_after=retry_after,
    )


def rate_limit_problem(*, limit: int, retry_after: int, instance: str | None = None) -> ProblemDetail:
    return problem(
        "rate-limit-exceeded",
        title="Rate limit exceeded",
        status=429,
        detail=f"{limit} requests per minute allowed. Try again in {retry_after} seconds.",
        instance=instance,
        retry_after=retry_after,
    )


def forbidden_problem(*, detail: str, instance: str | None = None) -> ProblemDetail:
    return problem(
        "forbidden",
        title="Forbidden",
        status=403,
        detail=detail,
        instance=instance,
    )


def unauthorized_problem(*, detail: str = "Bearer token required", instance: str | None = None) -> ProblemDetail:
    return problem(
        "unauthorized",
        title="Unauthorized",
        status=401,
        detail=detail,
        instance=instance,
    )
