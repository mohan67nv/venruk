"""TF-4 Encryption at rest — dev XOR stub; production uses KMS provider (MRP-12 / IF IS12)."""
from __future__ import annotations

import base64
import hashlib
import os
from dataclasses import dataclass
from typing import Protocol


class KmsProvider(Protocol):
    """Production KMS envelope encryption interface."""

    def encrypt(self, plaintext: bytes, key_id: str) -> bytes: ...

    def decrypt(self, ciphertext: bytes, key_id: str) -> bytes: ...


@dataclass(frozen=True)
class EncryptionContext:
    key_id: str
    algorithm: str = "AES-256-GCM"


def production_encryption_required() -> bool:
    return os.environ.get("VENRUK_PRODUCTION", "").lower() in ("1", "true", "yes")


def envelope_encrypt(plaintext: bytes, key_id: str) -> bytes:
    """Dev-only XOR placeholder — blocked when ``VENRUK_PRODUCTION=1``."""
    if production_encryption_required():
        raise RuntimeError(
            "Dev XOR encryption disabled in production; configure a KmsProvider "
            "(see docs/platform_qualification/IF_IS12_EVIDENCE.md)."
        )
    digest = hashlib.sha256(key_id.encode()).digest()
    return base64.b64encode(bytes(b ^ digest[i % len(digest)] for i, b in enumerate(plaintext)))


def envelope_decrypt(ciphertext: bytes, key_id: str) -> bytes:
    if production_encryption_required():
        raise RuntimeError("Dev XOR decryption disabled in production; configure a KmsProvider.")
    raw = base64.b64decode(ciphertext)
    digest = hashlib.sha256(key_id.encode()).digest()
    return bytes(b ^ digest[i % len(digest)] for i, b in enumerate(raw))


class DevXorKmsProvider:
    """Non-production KMS shim for integration tests."""

    def encrypt(self, plaintext: bytes, key_id: str) -> bytes:
        return envelope_encrypt(plaintext, key_id)

    def decrypt(self, ciphertext: bytes, key_id: str) -> bytes:
        return envelope_decrypt(ciphertext, key_id)
