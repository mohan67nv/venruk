"""
StoreReader — validated deserialization layer for the Intelligence Store.

All reads from ``.venruk/store/`` go through this class.  StoreReader is
responsible for:

  1. Reading raw bytes from disk.
  2. Parsing JSON without raising on unexpected keys (forward compat).
  3. Validating required structural fields.
  4. Raising ``StoreCorruptedError`` on invalid artefacts (never silent
     failures — corrupt data surfaces immediately).
  5. Returning typed objects (``ScanManifest``, ``StoreManifest``,
     ``StoreIndex``, ``ScanResult``).

Version negotiation
-------------------
``StoreReader`` checks the ``schema_version`` key of each artefact against
the supported-version sets in ``venruk.store._versions``.  An unknown
version raises ``UnsupportedStoreVersionError`` so that users receive an
actionable "please upgrade venruk" message instead of a cryptic
deserialization failure.

Forward compatibility
---------------------
Unknown keys are silently ignored everywhere (``from_dict()`` contract).
A newer venruk version may have written extra keys; the current reader
must still function correctly.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TYPE_CHECKING

from venruk.store.exceptions import (
    ManifestError,
    StoreCorruptedError,
    UnsupportedStoreVersionError,
)
from venruk.store._versions import (
    SUPPORTED_SCAN_ARTIFACT_VERSIONS,
    SUPPORTED_SCAN_MANIFEST_VERSIONS,
    SUPPORTED_STORE_INDEX_VERSIONS,
    SUPPORTED_STORE_MANIFEST_VERSIONS,
)

if TYPE_CHECKING:
    from venruk.core.models import ScanResult
    from venruk.store._models import ScanManifest, StoreIndex, StoreManifest


class StoreReader:
    """
    Deserialises and validates Intelligence Store artefacts from disk.

    All read paths are static methods so that the reader can be used
    without instantiation.  FilesystemStore instantiates it for
    convenience, but callers can also call the static methods directly.

    Raises
    ------
    StoreCorruptedError
        When an artefact is not valid JSON or fails structural checks.
    UnsupportedStoreVersionError
        When an artefact's ``schema_version`` is not in the supported set.
    ManifestError
        When a manifest file is missing or fails validation.
    """

    # ── Low-level JSON loading ────────────────────────────────────────────────

    @staticmethod
    def _load_json(path: Path) -> dict[str, Any]:
        """
        Read and parse *path* as JSON.

        Raises ``StoreCorruptedError`` on I/O errors or invalid JSON.
        """
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise StoreCorruptedError(
                f"Cannot read store artefact '{path}': {exc}"
            ) from exc
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise StoreCorruptedError(
                f"Store artefact '{path}' contains invalid JSON: {exc}"
            ) from exc
        if not isinstance(data, dict):
            raise StoreCorruptedError(
                f"Store artefact '{path}' must be a JSON object, "
                f"got {type(data).__name__}"
            )
        return data

    # ── Typed artefact readers ────────────────────────────────────────────────

    @staticmethod
    def read_store_manifest(path: Path) -> "StoreManifest":
        """
        Read and validate the store-level manifest at *path*.

        Raises ``ManifestError`` if *path* does not exist.
        Raises ``StoreCorruptedError`` if it contains invalid data.
        Raises ``UnsupportedStoreVersionError`` if the version is unknown.
        """
        if not path.exists():
            raise ManifestError(f"Store manifest not found at '{path}'")

        from venruk.store._models import StoreManifest

        data = StoreReader._load_json(path)
        sv = data.get("schema_version", "")
        if sv and sv not in SUPPORTED_STORE_MANIFEST_VERSIONS:
            raise UnsupportedStoreVersionError(sv, SUPPORTED_STORE_MANIFEST_VERSIONS)
        return StoreManifest.from_dict(data)

    @staticmethod
    def read_store_index(path: Path) -> "StoreIndex":
        """
        Read and validate the store index at *path*.

        Returns an empty ``StoreIndex`` if *path* does not exist (the index
        is lazily created — an empty store has no index file yet).
        """
        from venruk.store._models import StoreIndex

        if not path.exists():
            return StoreIndex()

        data = StoreReader._load_json(path)
        sv = data.get("schema_version", "")
        if sv and sv not in SUPPORTED_STORE_INDEX_VERSIONS:
            raise UnsupportedStoreVersionError(sv, SUPPORTED_STORE_INDEX_VERSIONS)
        return StoreIndex.from_dict(data)

    @staticmethod
    def read_store_index_from_file(fh) -> "StoreIndex | None":
        """Read a StoreIndex from an already-open (and locked) file handle.

        Returns None if the file is empty or not yet initialised.
        """
        import json

        content = fh.read()
        if not content.strip():
            return None
        data = json.loads(content)
        sv = data.get("schema_version", "")
        if sv and sv not in SUPPORTED_STORE_INDEX_VERSIONS:
            raise UnsupportedStoreVersionError(sv, SUPPORTED_STORE_INDEX_VERSIONS)
        from venruk.store._models import StoreIndex

        return StoreIndex.from_dict(data)

    @staticmethod
    def read_scan_artifact(path: Path) -> "ScanResult":
        """
        Read and deserialise a full scan artifact at *path*.

        The artifact is a JSON file with a top-level ``"scan_result"`` key
        containing the ScanResult payload as produced by
        ``ScanResult.to_dict()``.

        Raises ``StoreCorruptedError`` if *path* does not exist or the
        structure is invalid.
        """
        from venruk.core.models import ScanResult
        from venruk.core.serialization import validate_scan_schema

        if not path.exists():
            raise StoreCorruptedError(f"Scan artifact not found at '{path}'")

        data = StoreReader._load_json(path)

        # Version check on the artifact envelope
        av = data.get("artifact_version", "")
        if av and av not in SUPPORTED_SCAN_ARTIFACT_VERSIONS:
            raise UnsupportedStoreVersionError(av, SUPPORTED_SCAN_ARTIFACT_VERSIONS)

        # Validate + reconstruct the ScanResult
        scan_data = data.get("scan_result")
        if not isinstance(scan_data, dict):
            raise StoreCorruptedError(
                f"Scan artifact at '{path}' is missing 'scan_result' object"
            )
        ok, errors = validate_scan_schema(scan_data)
        if not ok:
            raise StoreCorruptedError(
                f"Scan artifact at '{path}' failed schema validation: {errors}"
            )
        return ScanResult.from_dict(scan_data)

    @staticmethod
    def read_scan_manifest_from_artifact(path: Path) -> "ScanManifest":
        """
        Extract and return the ScanManifest embedded in a scan artifact.

        This is cheaper than reconstructing the full ScanResult when only
        the summary metadata is needed.
        """
        from venruk.store._models import ScanManifest

        data = StoreReader._load_json(path)
        manifest_data = data.get("manifest")
        if not isinstance(manifest_data, dict):
            raise StoreCorruptedError(
                f"Scan artifact at '{path}' is missing 'manifest' object"
            )
        sv = manifest_data.get("schema_version", "")
        if sv and sv not in SUPPORTED_SCAN_MANIFEST_VERSIONS:
            raise UnsupportedStoreVersionError(sv, SUPPORTED_SCAN_MANIFEST_VERSIONS)
        return ScanManifest.from_dict(manifest_data)

    @staticmethod
    def read_latest_scan_id(path: Path) -> str | None:
        """
        Read the scan_id from the ``latest`` pointer file at *path*.

        Returns ``None`` if *path* does not exist (empty store).
        Raises ``StoreCorruptedError`` if the file is unreadable.
        """
        if not path.exists():
            return None
        try:
            content = path.read_text(encoding="utf-8").strip()
            return content or None
        except OSError as exc:
            raise StoreCorruptedError(
                f"Cannot read 'latest' pointer at '{path}': {exc}"
            ) from exc
