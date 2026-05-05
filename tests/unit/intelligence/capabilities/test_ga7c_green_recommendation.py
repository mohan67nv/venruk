"""GA-7C GREEN — EngineeringRecommendationEngine."""
from __future__ import annotations
import pytest
from venruk.intelligence.capabilities.recommendation import (
    EngineeringRecommendationEngine, EngineeringRecommendation,
    RecommendationType, ImpactLevel,
)
from venruk.intelligence.capabilities.capability_models import RepositoryCapability, CapabilityStatus
from venruk.intelligence.capabilities.catalog import CapabilityCatalog
from venruk.intelligence.capabilities.duplicate import DuplicateReport


class TestEngineeringRecommendation:
    def test_frozen(self):
        r = EngineeringRecommendation.build(RecommendationType.REUSE, "Reuse Auth.")
        with pytest.raises(AttributeError):
            r.title = "changed"

    def test_is_high_confidence(self):
        r = EngineeringRecommendation.build(RecommendationType.REUSE, "Reuse", confidence=0.8)
        assert r.is_high_confidence

    def test_build_produces_id(self):
        r = EngineeringRecommendation.build(RecommendationType.REUSE, "Title")
        assert r.recommendation_id.startswith("rec.")


class TestEngineeringRecommendationEngine:
    def test_recommend_reuse(self):
        engine = EngineeringRecommendationEngine()
        cap = RepositoryCapability.build("AuthService", category="authentication", consumers=("a", "b"))
        rec = engine.recommend_reuse(cap)
        assert rec.recommendation_type == RecommendationType.REUSE

    def test_recommend_from_duplicates(self):
        engine = EngineeringRecommendationEngine()
        cat = CapabilityCatalog()
        cap = RepositoryCapability.build("AuthService")
        cat.add(cap)
        report = DuplicateReport(
            duplicate_capability_id=cap.capability_id,
            proposed_name="JwtAuth", existing_name="AuthService",
            similarity_score=0.9, match_type="exact", confidence=0.95,
            evidence=("Tag match: jwt",),
            recommendation="Reuse existing implementation.",
        )
        recs = engine.recommend_from_duplicates(cat, (report,))
        assert len(recs) == 1
        assert recs[0].recommendation_type == RecommendationType.AVOID_DUPLICATE

    def test_recommend_merge_duplicates(self):
        engine = EngineeringRecommendationEngine()
        cat = CapabilityCatalog()
        a = RepositoryCapability.build("AuthService")
        b = RepositoryCapability.build("AuthManager")
        cat.add(a)
        cat.add(b)
        recs = engine.recommend_merge_duplicates(((a.capability_id, b.capability_id),), cat)
        assert len(recs) == 1

    def test_recommend_modernize(self):
        engine = EngineeringRecommendationEngine()
        caps = (
            RepositoryCapability.build("OldAuth", status=CapabilityStatus.DEPRECATED),
        )
        recs = engine.recommend_modernize(caps)
        assert len(recs) == 1

    def test_all_recommendations(self):
        engine = EngineeringRecommendationEngine()
        cat = CapabilityCatalog()
        cap = RepositoryCapability.build("AuthService", consumers=("c1",))
        cap2 = cap.updated("s2", None)  # make it persistent
        cat.add(cap2)
        recs = engine.all_recommendations(cat)
        assert len(recs) > 0
