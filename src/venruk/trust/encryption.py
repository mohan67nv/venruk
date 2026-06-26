"""TF-4 Encryption at rest (pilot)."""
from __future__ import annotations

import base64
import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class EncryptionContext:
    key_id: str
    algorithm: str = "AES-256-GCM"


def envelope_encrypt(plaintext: bytes, key_id: str) -> bytes:
    """Placeholder envelope encryption until KMS integration."""
    digest = hashlib.sha256(key_id.encode()).digest()
    return base64.b64encode(bytes(b ^ digest[i % len(digest)] for i, b in enumerate(plaintext)))


def envelope_decrypt(ciphertext: bytes, key_id: str) -> bytes:
    raw = base64.b64decode(ciphertext)
    digest = hashlib.sha256(key_id.encode()).digest()
    return bytes(b ^ digest[i % len(digest)] for i, b in enumerate(raw))
