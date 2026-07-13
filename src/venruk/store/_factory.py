"""
StoreFactory — backend-agnostic Intelligence Store resolver.

The factory is the single point where backend selection occurs.  All
consumers (CLI commands, Dashboard, AI Copilot, Enterprise APIs) call
``StoreFactory.create()`` or ``StoreFactory.resolve()`` and receive an
``IntelligenceStore`` instance without knowing which backend is in use.

Backend resolution order
------------------------
1. Explicit *backend* parameter passed to ``create()`` / ``resolve()``.
2. ``VENRUK_STORE_BACKEND`` environment variable.
3. Default: ``"filesystem"`` (``FilesystemStore``).

Supported backends (GA-4B)
--------------------------
  "filesystem"  →  FilesystemStore  (JSON files under .venruk/store/)

Future backends (not implemented here)
--------------------------------------
  "postgresql"  →  PostgreSQLStore  (GA-4D)
  "supabase"    →  SupabaseStore    (GA-4E)
  "s3"          →  S3Store          (GA-4D)

Adding a new backend requires only:
  1. Create a subclass of IntelligenceStore.
  2. Register it in the ``_REGISTRY`` dict below.
  3. Zero changes to any consumer.

Environment variable reference
------------------------------
  VENRUK_STORE_BACKEND    — backend name (default: "filesystem")
  VENRUK_STORE_PATH       — override for the store root directory
                            (useful in CI/CD to point to an artifact cache)
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from venruk.store._base import IntelligenceStore

if TYPE_CHECKING:
    pass


# ── Backend registry ──────────────────────────────────────────────────────────
# Maps backend name → lazy importer callable.
# Lazy so that future PostgreSQL/Supabase imports don't fail on a developer
# machine that has only the filesystem backend available.

def _filesystem_factory(project_root: Path, **_kwargs: object) -> IntelligenceStore:
    from venruk.store._filesystem import FilesystemStore
    return FilesystemStore.init(project_root)


def _postgresql_factory(project_root: Path, **kwargs: object) -> IntelligenceStore:
    from venruk.store._postgres import PostgreSQLStore
    return PostgreSQLStore.init(project_root, **kwargs)


_REGISTRY: dict[str, object] = {
    "filesystem": _filesystem_factory,
    "postgresql": _postgresql_factory,
    # "supabase":   _supabase_factory,
    # "s3":         _s3_factory,
}


class StoreFactory:
    """
    Backend-agnostic factory for IntelligenceStore instances.

    Consumers must always obtain a store through this factory — never by
    instantiating ``FilesystemStore`` directly.  This guarantees that
    switching to a different backend requires zero changes in consumers.

    Usage
    -----
    ::

        # Simple: use defaults (filesystem, cwd or VENRUK_STORE_PATH)
        store = StoreFactory.create(project_root)

        # Explicit backend
        store = StoreFactory.create(project_root, backend="filesystem")

        # Resolve existing without creating
        store = StoreFactory.resolve(project_root)

    """

    @classmethod
    def create(
        cls,
        project_root: Path,
        *,
        backend: str | None = None,
        **backend_kwargs: object,
    ) -> IntelligenceStore:
        """
        Create and initialise an IntelligenceStore for *project_root*.

        Parameters
        ----------
        project_root:
            Repository root directory.
        backend:
            Backend name.  If ``None``, resolved from
            ``VENRUK_STORE_BACKEND`` env var, then defaults to
            ``"filesystem"``.
        **backend_kwargs:
            Passed verbatim to the backend factory.

        Returns
        -------
        IntelligenceStore

        Raises
        ------
        ValueError
            If *backend* is not in the registry.
        """
        resolved_backend = backend or os.environ.get("VENRUK_STORE_BACKEND", "filesystem")
        factory = _REGISTRY.get(resolved_backend)
        if factory is None:
            available = ", ".join(sorted(_REGISTRY.keys()))
            raise ValueError(
                f"Unknown store backend '{resolved_backend}'. "
                f"Available backends: {available}"
            )
        root = cls._resolve_root(project_root)
        return factory(root, **backend_kwargs)  # type: ignore[operator]

    @classmethod
    def resolve(
        cls,
        project_root: Path,
        *,
        backend: str | None = None,
    ) -> IntelligenceStore:
        """
        Open an existing store at *project_root* without initialising.

        Use ``create()`` for first-time setup; use ``resolve()`` when the
        store is expected to already exist.

        Raises
        ------
        StoreNotInitializedError
            If no store is found at *project_root*.
        ValueError
            If *backend* is unknown.
        """
        resolved_backend = backend or os.environ.get("VENRUK_STORE_BACKEND", "filesystem")
        root = cls._resolve_root(project_root)
        if resolved_backend == "filesystem":
            from venruk.store._filesystem import FilesystemStore

            return FilesystemStore.from_project(root)
        if resolved_backend == "postgresql":
            from venruk.store._postgres import PostgreSQLStore

            store = PostgreSQLStore(project_root)
            if store._database_url:
                store._verify_schema()
            return store
        raise ValueError(
            f"Backend '{resolved_backend}' does not support resolve(). "
            "Use create() for first-time setup."
        )

    @classmethod
    def registered_backends(cls) -> list[str]:
        """Return sorted list of registered backend names."""
        return sorted(_REGISTRY.keys())

    @staticmethod
    def _resolve_root(project_root: Path) -> Path:
        """
        Apply VENRUK_STORE_PATH override if set, otherwise use project_root.
        """
        override = os.environ.get("VENRUK_STORE_PATH")
        if override:
            return Path(override)
        return project_root
