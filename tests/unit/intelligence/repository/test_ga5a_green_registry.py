"""GA-5A GREEN tests — CapabilityRegistry and RepositoryCapability ABC."""
from __future__ import annotations
import pytest
from venruk.intelligence.repository.capability import RepositoryCapability
from venruk.intelligence.repository.registry import (
    PLANNED_CAPABILITIES, CapabilityAlreadyRegisteredError,
    CapabilityNotFoundError, CapabilityRegistry,
)
from venruk.intelligence.repository.models import (
    ObservationKind, RepositoryObservation,
)


class _StubCapability(RepositoryCapability):
    capability_id = "capability.stub"
    description = "Stub for testing"

    def run(self, knowledge):
        return [RepositoryObservation(
            observation_id="obs-stub",
            capability_id=self.capability_id,
            kind=ObservationKind.GENERIC,
            title="Stub observation",
            description="test",
        )]


class _AnotherCapability(RepositoryCapability):
    capability_id = "capability.another"
    description = "Another stub"

    def run(self, knowledge):
        return []


class TestCapabilityABC:
    def test_cannot_instantiate_directly(self):
        with pytest.raises(TypeError):
            RepositoryCapability()

    def test_run_is_abstract(self):
        assert "run" in RepositoryCapability.__abstractmethods__

    def test_subclass_instantiable(self):
        cap = _StubCapability()
        assert cap.capability_id == "capability.stub"

    def test_describe_returns_dict(self):
        cap = _StubCapability()
        d = cap.describe()
        assert d["capability_id"] == "capability.stub"
        assert "description" in d
        assert "version" in d

    def test_can_run_default_no_findings_requirement(self):
        class NoFindingsCap(RepositoryCapability):
            capability_id = "capability.nofind"
            requires_findings = False

            def run(self, knowledge):
                return []

        cap = NoFindingsCap()

        class FakeKnowledge:
            has_findings = False
            has_attack_paths = False

        assert cap.can_run(FakeKnowledge()) is True

    def test_can_run_skips_when_no_findings(self):
        cap = _StubCapability()  # requires_findings=True (default)

        class FakeKnowledge:
            has_findings = False
            has_attack_paths = False

        assert cap.can_run(FakeKnowledge()) is False

    def test_can_run_ok_with_findings(self):
        cap = _StubCapability()

        class FakeKnowledge:
            has_findings = True
            has_attack_paths = False

        assert cap.can_run(FakeKnowledge()) is True

    def test_requires_attack_paths_respected(self):
        class AttackPathCap(RepositoryCapability):
            capability_id = "capability.ap"
            requires_attack_paths = True

            def run(self, knowledge):
                return []

        cap = AttackPathCap()

        class FakeKnowledge:
            has_findings = True
            has_attack_paths = False

        assert cap.can_run(FakeKnowledge()) is False

        class FakeKnowledge2:
            has_findings = True
            has_attack_paths = True

        assert cap.can_run(FakeKnowledge2()) is True


class TestCapabilityRegistry:
    def test_empty_registry(self):
        reg = CapabilityRegistry()
        assert len(reg) == 0
        assert reg.all_capabilities() == []

    def test_register_capability(self):
        reg = CapabilityRegistry()
        reg.register(_StubCapability())
        assert len(reg) == 1

    def test_register_two_capabilities(self):
        reg = CapabilityRegistry()
        reg.register(_StubCapability())
        reg.register(_AnotherCapability())
        assert len(reg) == 2

    def test_registration_order_preserved(self):
        reg = CapabilityRegistry()
        reg.register(_StubCapability())
        reg.register(_AnotherCapability())
        ids = reg.capability_ids()
        assert ids[0] == "capability.stub"
        assert ids[1] == "capability.another"

    def test_duplicate_registration_raises(self):
        reg = CapabilityRegistry()
        reg.register(_StubCapability())
        with pytest.raises(CapabilityAlreadyRegisteredError) as exc_info:
            reg.register(_StubCapability())
        assert "capability.stub" in str(exc_info.value)

    def test_get_existing_capability(self):
        reg = CapabilityRegistry()
        cap = _StubCapability()
        reg.register(cap)
        assert reg.get("capability.stub") is cap

    def test_get_missing_raises(self):
        reg = CapabilityRegistry()
        with pytest.raises(CapabilityNotFoundError):
            reg.get("capability.nonexistent")

    def test_has_returns_true(self):
        reg = CapabilityRegistry()
        reg.register(_StubCapability())
        assert reg.has("capability.stub") is True

    def test_has_returns_false_when_missing(self):
        reg = CapabilityRegistry()
        assert reg.has("capability.stub") is False

    def test_unregister(self):
        reg = CapabilityRegistry()
        reg.register(_StubCapability())
        reg.unregister("capability.stub")
        assert len(reg) == 0
        assert reg.has("capability.stub") is False

    def test_unregister_missing_raises(self):
        reg = CapabilityRegistry()
        with pytest.raises(CapabilityNotFoundError):
            reg.unregister("capability.nonexistent")

    def test_planned_capabilities_not_empty(self):
        reg = CapabilityRegistry()
        planned = reg.planned_capability_ids()
        assert len(planned) > 5

    def test_planned_capabilities_include_future_ones(self):
        assert "capability.semantic_duplicate_detection" in PLANNED_CAPABILITIES
        assert "capability.dead_code_discovery" in PLANNED_CAPABILITIES
        assert "capability.compliance_discovery" in PLANNED_CAPABILITIES

    def test_repr(self):
        reg = CapabilityRegistry()
        reg.register(_StubCapability())
        assert "capability.stub" in repr(reg)
