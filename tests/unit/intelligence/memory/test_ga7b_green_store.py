"""GA-7B GREEN — MemoryStore / InMemoryStore contract tests."""
from __future__ import annotations
import pytest
from venruk.intelligence.memory.models import MemoryState
from venruk.intelligence.memory.store import InMemoryStore, MemoryStore
import abc


class TestMemoryStoreABC:
    def test_is_abstract(self):
        assert issubclass(MemoryStore, abc.ABC)

    def test_cannot_instantiate_abc(self):
        with pytest.raises(TypeError):
            MemoryStore()


class TestInMemoryStore:
    def test_load_returns_none_for_missing(self):
        store = InMemoryStore()
        assert store.load_state("missing-repo") is None

    def test_save_and_load_roundtrip(self):
        store = InMemoryStore()
        state = MemoryState(repo_id="repo-1")
        store.save_state(state)
        loaded = store.load_state("repo-1")
        assert loaded is not None
        assert loaded.repo_id == "repo-1"

    def test_exists_false_before_save(self):
        store = InMemoryStore()
        assert not store.exists("repo-x")

    def test_exists_true_after_save(self):
        store = InMemoryStore()
        store.save_state(MemoryState(repo_id="repo-y"))
        assert store.exists("repo-y")

    def test_delete_existing(self):
        store = InMemoryStore()
        store.save_state(MemoryState(repo_id="repo-del"))
        assert store.delete("repo-del")
        assert not store.exists("repo-del")

    def test_delete_missing_returns_false(self):
        store = InMemoryStore()
        assert not store.delete("nonexistent")

    def test_list_repos_empty(self):
        store = InMemoryStore()
        assert store.list_repos() == ()

    def test_list_repos(self):
        store = InMemoryStore()
        store.save_state(MemoryState(repo_id="a"))
        store.save_state(MemoryState(repo_id="b"))
        repos = store.list_repos()
        assert "a" in repos
        assert "b" in repos

    def test_overwrite_existing_state(self):
        store = InMemoryStore()
        store.save_state(MemoryState(repo_id="r", scan_history=("s1",)))
        store.save_state(MemoryState(repo_id="r", scan_history=("s1", "s2")))
        loaded = store.load_state("r")
        assert loaded.scan_count == 2

    def test_len(self):
        store = InMemoryStore()
        store.save_state(MemoryState(repo_id="a"))
        store.save_state(MemoryState(repo_id="b"))
        assert len(store) == 2
