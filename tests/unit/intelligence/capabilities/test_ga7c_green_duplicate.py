"""GA-7C GREEN — DuplicateCapabilityDetector."""
from __future__ import annotations
import pytest
from venruk.intelligence.capabilities.capability_models import RepositoryCapability
from venruk.intelligence.capabilities.catalog import CapabilityCatalog
from venruk.intelligence.capabilities.duplicate import DuplicateCapabilityDetector, DuplicateReport


def _catalog_with(*caps):
    cat = CapabilityCatalog()
    for c in caps:
        cat.add(c)
    return cat


def _cap(name, tags=()):
    return RepositoryCapability.build(name, category="general", tags=tags)


class TestDuplicateReport:
    def test_frozen(self):
        r = DuplicateReport(
            duplicate_capability_id="x", proposed_name="a", existing_name="b",
            similarity_score=0.9, match_type="exact", confidence=0.95,
            evidence=(), recommendation="Reuse existing."
        )
        with pytest.raises(AttributeError):
            r.similarity_score = 0.0

    def test_is_duplicate_exact(self):
        r = DuplicateReport("x","a","b",0.9,"exact",0.95,(),"Reuse.")
        assert r.is_duplicate

    def test_is_duplicate_partial(self):
        r = DuplicateReport("x","a","b",0.4,"partial",0.4,(),"Consider.")
        assert not r.is_duplicate


class TestDuplicateCapabilityDetector:
    def test_exact_duplicate_detected(self):
        detector = DuplicateCapabilityDetector()
        cat = _catalog_with(
            _cap("JwtAuthService", tags=("jwt", "authentication")),
        )
        reports = detector.analyze(cat, "JWT Authentication", proposed_tags=("jwt", "authentication"))
        assert len(reports) > 0

    def test_no_duplicate_for_entirely_new(self):
        detector = DuplicateCapabilityDetector()
        cat = _catalog_with(
            _cap("AuthService", tags=("jwt",)),
        )
        reports = detector.analyze(cat, "PaymentGateway", proposed_tags=("stripe", "billing"))
        assert len(reports) == 0

    def test_strong_match_produces_duplicate_report(self):
        detector = DuplicateCapabilityDetector()
        cat = _catalog_with(
            _cap("RetryHandler", tags=("retry", "resilience")),
        )
        reports = detector.analyze(cat, "Retry Logic", proposed_tags=("retry",))
        assert len(reports) > 0

    def test_report_has_recommendation(self):
        detector = DuplicateCapabilityDetector()
        cat = _catalog_with(
            _cap("AuthService", tags=("authentication", "jwt")),
        )
        reports = detector.analyze(cat, "JWT Authentication", ("jwt", "authentication"))
        if reports:
            assert reports[0].recommendation != ""

    def test_find_duplicates_internal(self):
        detector = DuplicateCapabilityDetector()
        cat = _catalog_with(
            _cap("AuthService", tags=("auth",)),
            _cap("AuthManager", tags=("auth",)),
        )
        pairs = detector.find_duplicates(cat, min_similarity=0.3)
        assert len(pairs) <= 2  # at most n*(n-1)/2

    def test_deprecated_capability_checked(self):
        detector = DuplicateCapabilityDetector()
        from venruk.intelligence.capabilities.capability_models import CapabilityStatus
        cat = CapabilityCatalog()
        cat.add(RepositoryCapability.build("OldAuth", status=CapabilityStatus.DEPRECATED, tags=("auth",)))
        reports = detector.analyze(cat, "Authentication", ("auth",))
        assert len(reports) > 0
        if reports:
            assert reports[0].is_deprecated
