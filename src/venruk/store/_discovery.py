"""
Store discovery — finding and creating Intelligence Stores on the filesystem.

These are the entry-point functions that all callers use to obtain a
store instance.  No caller should import ``FilesystemStore`` directly;
they should use ``discover_store()`` or ``create_store()`` and receive an
``IntelligenceStore`` interface.

This separation keeps the backend selection as a pure implementation
detail: a future ``VENRUK_STORE_BACKEND=postgres`` environment variable
can redirect ``discover_store()`` to return a ``PostgreSQLStore`` without
changing any caller.

Functions
---------
discover_store(path)
    Walk up from *path* until a ``.venruk/store`` directory with a valid
    manifest is found.  Returns the store or ``None``.

create_store(path)
    Initialise a new store at *path*.  Raises ``StoreNotInitializedError``
    if the directory is not writable.

is_store_initialized(path)
    Return ``True`` if *path* contains an initialised store.

get_or_create_store(path)
    Discover an existing store or create a new one if absent.

open_store(path)
    Open an existing store, raising ``StoreNotInitializedError`` if absent.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.store._base import IntelligenceStore


_VENRUK_DIR = ".venruk"
_STORE_DIR = "store"
_MAX_WALK_DEPTH = 10


def _store_root(project_root: Path) -> Path:
    return project_root / _VENRUK_DIR / _STORE_DIR


def is_store_initialized(path: Path) -> bool:
    """
    Return ``True`` if an Intelligence Store exists at *path*.

    *path* can be either the project root (``.venruk/store`` will be
    checked inside it) or directly the ``.venruk/store`` directory.

    Parameters
    ----------
    path:
        Directory to check.

    Returns
    -------
    bool
        ``True`` if a valid ``store_manifest.json`` is present.
    """
    # Accept both the project root and the store root directly
    candidate = _store_root(path)
    if not candidate.exists():
        # Maybe path IS the store root
        candidate = path

    manifest_path = candidate / "store_manifest.json"
    return manifest_path.exists()


def create_store(
    project_root: Path,
    *,
    engine_version: str | None = None,
) -> "IntelligenceStore":
    """
    Initialise and return a new Intelligence Store at *project_root*.

    Creates ``.venruk/store/`` and all required sub-directories and
    writes the initial ``store_manifest.json``.  Safe to call on a
    directory that already has a store (idempotent).

    Parameters
    ----------
    project_root:
        Repository root directory.
    engine_version:
        Venruk engine version performing the initialisation.  Defaults to
        the package ``__version__``.

    Returns
    -------
    IntelligenceStore
        A ``FilesystemStore`` instance backed by
        ``project_root/.venruk/store/``.
    """
    from venruk import __version__
    from venruk.store._filesystem import FilesystemStore

    return FilesystemStore.init(
        project_root,
        engine_version=engine_version or __version__,
    )


def discover_store(start_path: Path) -> "IntelligenceStore | None":
    """
    Walk up from *start_path* to find an initialised Intelligence Store.

    Walks up the directory tree (up to ``_MAX_WALK_DEPTH`` levels) looking
    for the first ancestor that contains a valid ``.venruk/store/`` with a
    ``store_manifest.json``.

    Parameters
    ----------
    start_path:
        Starting directory for the search (typically ``Path.cwd()``).

    Returns
    -------
    IntelligenceStore or None
        The store instance if found, or ``None`` if no store is found in
        any ancestor directory.
    """
    from venruk.store._filesystem import FilesystemStore

    current = start_path.resolve()
    for _ in range(_MAX_WALK_DEPTH):
        if is_store_initialized(current):
            try:
                return FilesystemStore.from_project(current)
            except Exception:
                pass
        parent = current.parent
        if parent == current:
            break
        current = parent
    return None


def get_or_create_store(
    project_root: Path,
    *,
    engine_version: str | None = None,
) -> "IntelligenceStore":
    """
    Return an existing store or create a new one.

    If a store already exists at *project_root*, open it.  Otherwise
    create a new one.

    Parameters
    ----------
    project_root:
        Repository root directory.
    engine_version:
        Passed to ``create_store()`` when creating a new store.

    Returns
    -------
    IntelligenceStore
    """
    if is_store_initialized(project_root):
        return open_store(project_root)
    return create_store(project_root, engine_version=engine_version)


def open_store(project_root: Path) -> "IntelligenceStore":
    """
    Open an existing store at *project_root*.

    Raises
    ------
    StoreNotInitializedError
        If no store exists at *project_root*.
    """
    from venruk.store._filesystem import FilesystemStore
    return FilesystemStore.from_project(project_root)
