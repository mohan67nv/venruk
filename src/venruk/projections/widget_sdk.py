"""ENG-0404 — Widget SDK (Gen6, flag-gated: gen6_widget_sdk).

A formal authoring contract for custom widgets that coexist with the canonical
65-widget catalog (ENG-0403). The SDK:

  * validates a custom widget slug does NOT collide with the canonical catalog;
  * validates the declared ``WidgetType`` is real;
  * validates required data keys are present at build time;
  * produces a standard ``WidgetDTO`` — custom widgets are first-class, not a
    parallel rendering path.

Gated behind ``gen6_widget_sdk`` (default OFF): custom widget registration and
build raise ``PermissionError`` when the flag is disabled, so no Gen6 path runs
in production without opt-in. Lives in the projections layer (respects the
projections import law — no scanners/pipeline/app imports).
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from venruk.projections.models import WidgetDTO, WidgetType
from venruk.projections.widget_catalog import canonical_widget_slugs

WIDGET_SDK_VERSION = "widget-sdk/1.0"

_FLAG = "gen6_widget_sdk"

# A render function maps validated data -> WidgetDTO.
RenderFn = Callable[[dict[str, Any]], WidgetDTO]


class WidgetSDKError(Exception):
    """Raised on invalid widget spec, slug collision, or missing data."""


@dataclass(frozen=True)
class WidgetSpec:
    """Declarative custom-widget definition."""

    slug: str
    widget_type: WidgetType
    title: str
    required_data_keys: tuple[str, ...] = ()
    version: str = "1.0.0"

    def to_dict(self) -> dict[str, Any]:
        return {
            "slug": self.slug,
            "widget_type": self.widget_type.value,
            "title": self.title,
            "required_data_keys": list(self.required_data_keys),
            "version": self.version,
            "sdk_version": WIDGET_SDK_VERSION,
        }


@dataclass(frozen=True)
class _RegisteredWidget:
    spec: WidgetSpec
    render: RenderFn


class WidgetSDKRegistry:
    """Registry for SDK-authored custom widgets (ENG-0404)."""

    def __init__(self, *, flags: Any | None = None) -> None:
        if flags is None:
            from venruk.engineering_os.feature_flags import FeatureFlagsRuntime

            flags = FeatureFlagsRuntime()
        self._flags = flags
        self._widgets: dict[str, _RegisteredWidget] = {}

    @property
    def enabled(self) -> bool:
        return self._flags.is_enabled(_FLAG)

    def _guard(self) -> None:
        if not self.enabled:
            raise PermissionError(f"Feature flag '{_FLAG}' is disabled — Widget SDK unavailable")

    def register(self, spec: WidgetSpec, render: RenderFn) -> None:
        """Register a custom widget. Rejects canonical-slug collisions + dup slugs."""
        self._guard()
        if not spec.slug or not spec.slug.strip():
            raise WidgetSDKError("widget slug must be non-empty")
        if spec.slug in canonical_widget_slugs():
            raise WidgetSDKError(
                f"slug '{spec.slug}' collides with a canonical catalog widget (ENG-0403)"
            )
        if spec.slug in self._widgets:
            raise WidgetSDKError(f"slug '{spec.slug}' already registered")
        if not isinstance(spec.widget_type, WidgetType):
            raise WidgetSDKError(f"invalid widget_type: {spec.widget_type!r}")
        self._widgets[spec.slug] = _RegisteredWidget(spec=spec, render=render)

    def build(self, slug: str, data: dict[str, Any]) -> WidgetDTO:
        """Build a WidgetDTO from a registered custom widget + validated data."""
        self._guard()
        registered = self._widgets.get(slug)
        if registered is None:
            raise WidgetSDKError(f"unknown custom widget: {slug}")
        missing = [k for k in registered.spec.required_data_keys if k not in data]
        if missing:
            raise WidgetSDKError(f"widget '{slug}' missing required data keys: {missing}")
        dto = registered.render(data)
        if not isinstance(dto, WidgetDTO):
            raise WidgetSDKError(f"widget '{slug}' render did not return a WidgetDTO")
        return dto

    def list_specs(self) -> list[dict[str, Any]]:
        return [w.spec.to_dict() for w in self._widgets.values()]

    def is_registered(self, slug: str) -> bool:
        return slug in self._widgets


_registry: WidgetSDKRegistry | None = None


def get_widget_sdk_registry() -> WidgetSDKRegistry:
    global _registry
    if _registry is None:
        _registry = WidgetSDKRegistry()
    return _registry


def reset_widget_sdk_registry() -> None:
    global _registry
    _registry = None
