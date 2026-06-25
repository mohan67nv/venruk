"""GA-7C GREEN — CapabilityCatalog."""
from __future__ import annotations
import pytest
from venruk.intelligence.capabilities.capability_models import RepositoryCapability, CapabilityStatus
from venruk.intelligence.capabilities.catalog import CapabilityCatalog


def _cap(name, category="authentication", tags=("jwt",), **kw):
    return RepositoryCapability.build(name, category=category, tags=tags, **kw)


class TestCapabilityCatalog:
    def test_add_and_find(self):
        cat = CapabilityCatalog()
        cap = _cap("AuthService")
        cat.add(cap)
        assert cat.find(cap.capability_id) is cap

    def test_get_raises_keyerror(self):
        cat = CapabilityCatalog()
        with pytest.raises(KeyError):
            cat.get("nonexistent")

    def test_list_capabilities(self):
        cat = CapabilityCatalog()
        cat.add(_cap("A"))
        cat.add(_cap("B"))
        assert cat.count == 2
        assert len(cat.list_capabilities()) == 2

    def test_list_active(self):
        cat = CapabilityCatalog()
        cat.add(_cap("A"))
        cat.add(_cap("B", tags=()))
        assert cat.active_count == 2

    def test_list_by_category(self):
        cat = CapabilityCatalog()
        cat.add(_cap("Auth", "authentication"))
        cat.add(_cap("Cache", "caching"))
        assert len(cat.list_by_category("authentication")) == 1

    def test_list_by_tag(self):
        cat = CapabilityCatalog()
        cat.add(_cap("Auth", tags=("jwt",)))
        assert len(cat.list_by_tag("jwt")) == 1

    def test_search_by_name(self):
        cat = CapabilityCatalog()
        cat.add(_cap("AuthService"))
        results = cat.search("auth")
        assert len(results) > 0

    def test_search_with_category_filter(self):
        cat = CapabilityCatalog()
        cat.add(_cap("Auth", "authentication"))
        cat.add(_cap("Cache", "caching"))
        results = cat.search("auth", category_filter="authentication")
        assert all(r.identity.category == "authentication" for r in results)

    def test_similar_capabilities(self):
        cat = CapabilityCatalog()
        a = _cap("JwtAuthService", "authentication", tags=("jwt",))
        b = _cap("OAuthService", "authentication", tags=("oauth",))
        cat.add(a)
        cat.add(b)
        sim = cat.similar_capabilities(a.capability_id, min_score=0.0)
        assert len(sim) == 1

    def test_has_idempotent(self):
        cat = CapabilityCatalog()
        cap = _cap("A")
        cat.add(cap)
        assert cat.has(cap.capability_id)

    def test_add_replaces_existing(self):
        cat = CapabilityCatalog()
        cap = _cap("Auth", confidence=0.5)
        cat.add(cap)
        cap2 = _cap("Auth", confidence=0.9)
        # Builds same id → same capability_id
        cat.add(cap2)
        assert cat.count == 1  # still 1, replaced

    def test_add_all(self):
        cat = CapabilityCatalog()
        cat.add_all((_cap("A"), _cap("B"), _cap("C")))
        assert cat.count == 3

    def test_deprecated_list(self):
        cat = CapabilityCatalog()
        cat.add(_cap("Old", status=CapabilityStatus.DEPRECATED))
        cat.add(_cap("New"))
        assert len(cat.list_deprecated()) == 1
        assert cat.deprecated_count == 1

    def test_provider_index(self):
        cat = CapabilityCatalog()
        cap = _cap("Auth", providers=("entity_a", "entity_b"))
        cat.add(cap)
        results = cat.list_by_provider("entity_a")
        assert len(results) == 1

    def test_capability_history(self):
        cat = CapabilityCatalog()
        cap = _cap("Auth")
        cat.add(cap)
        hist = cat.capability_history(cap.capability_id)
        assert len(hist) == 1
