"""Sprint 10+ Gen6 — Widget SDK (ENG-0404), flag-gated: gen6_widget_sdk."""
from __future__ import annotations

import pytest

from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.projections.models import WidgetDTO, WidgetType
from venruk.projections.widget_catalog import canonical_widget_slugs
from venruk.projections.widget_sdk import (
    WidgetSDKError,
    WidgetSDKRegistry,
    WidgetSpec,
    reset_widget_sdk_registry,
)


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_widget_sdk_registry()
    yield
    reset_widget_sdk_registry()


@pytest.fixture
def _enabled(monkeypatch) -> FeatureFlagsRuntime:
    monkeypatch.setenv("VENRUK_FF_GEN6_WIDGET_SDK", "true")
    return FeatureFlagsRuntime()


def _spec() -> WidgetSpec:
    return WidgetSpec(
        slug="team-velocity-custom",
        widget_type=WidgetType.KPI,
        title="Team Velocity",
        required_data_keys=("velocity", "sprint"),
    )


def _render(data: dict) -> WidgetDTO:
    return WidgetDTO(type=WidgetType.KPI, id="team-velocity-custom", data=data)


def test_flag_default_off() -> None:
    assert FeatureFlagsRuntime().is_enabled("gen6_widget_sdk") is False


def test_sdk_disabled_blocks_register_and_build() -> None:
    reg = WidgetSDKRegistry()
    assert reg.enabled is False
    with pytest.raises(PermissionError):
        reg.register(_spec(), _render)
    with pytest.raises(PermissionError):
        reg.build("team-velocity-custom", {})


def test_sdk_register_and_build(_enabled) -> None:
    reg = WidgetSDKRegistry(flags=_enabled)
    reg.register(_spec(), _render)
    assert reg.is_registered("team-velocity-custom")
    dto = reg.build("team-velocity-custom", {"velocity": 42, "sprint": "S12"})
    assert isinstance(dto, WidgetDTO)
    payload = dto.to_dict()
    assert payload["widget_id"] == "team-velocity-custom"
    assert payload["velocity"] == 42


def test_sdk_rejects_canonical_slug_collision(_enabled) -> None:
    reg = WidgetSDKRegistry(flags=_enabled)
    canonical = next(iter(canonical_widget_slugs()))
    spec = WidgetSpec(slug=canonical, widget_type=WidgetType.SUMMARY, title="dupe")
    with pytest.raises(WidgetSDKError) as exc:
        reg.register(spec, _render)
    assert "canonical" in str(exc.value)


def test_sdk_rejects_duplicate_slug(_enabled) -> None:
    reg = WidgetSDKRegistry(flags=_enabled)
    reg.register(_spec(), _render)
    with pytest.raises(WidgetSDKError):
        reg.register(_spec(), _render)


def test_sdk_validates_required_data_keys(_enabled) -> None:
    reg = WidgetSDKRegistry(flags=_enabled)
    reg.register(_spec(), _render)
    with pytest.raises(WidgetSDKError) as exc:
        reg.build("team-velocity-custom", {"velocity": 1})  # missing 'sprint'
    assert "sprint" in str(exc.value)


def test_sdk_rejects_empty_slug(_enabled) -> None:
    reg = WidgetSDKRegistry(flags=_enabled)
    with pytest.raises(WidgetSDKError):
        reg.register(WidgetSpec(slug="  ", widget_type=WidgetType.KPI, title="x"), _render)


def test_sdk_rejects_bad_render_output(_enabled) -> None:
    reg = WidgetSDKRegistry(flags=_enabled)
    reg.register(_spec(), lambda data: {"not": "a widget"})  # type: ignore[arg-type,return-value]
    with pytest.raises(WidgetSDKError):
        reg.build("team-velocity-custom", {"velocity": 1, "sprint": "S1"})


def test_sdk_list_specs(_enabled) -> None:
    reg = WidgetSDKRegistry(flags=_enabled)
    reg.register(_spec(), _render)
    specs = reg.list_specs()
    assert len(specs) == 1
    assert specs[0]["slug"] == "team-velocity-custom"
    assert specs[0]["sdk_version"] == "widget-sdk/1.0"


def test_eng0404_registered_partial() -> None:
    from venruk.platform.eng_capability_registry import get_eng_capability_registry

    rec = get_eng_capability_registry().get("ENG-0404")
    assert rec.module == "venruk.projections.widget_sdk"
    assert rec.status == "partial"
