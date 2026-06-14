"""FND2 — AES-256-GCM snapshot encryption at rest."""
from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class EncryptionTier(str, Enum):
    STANDARD = "standard"
    ENTERPRISE = "enterprise"
    AIR_GAPPED = "air_gapped"


DEK_SIZE_BYTES = 32
NONCE_SIZE_BYTES = 12


@dataclass(frozen=True)
class EncryptedSnapshot:
    ciphertext: bytes
    nonce: bytes
    key_id: str
    tier: EncryptionTier = EncryptionTier.STANDARD


class SnapshotEncryptor:
    """
    AES-256-GCM envelope encryption for snapshot payloads.

    GCM provides confidentiality and integrity. Nonces are random per encryption.
    """

    def generate_dek(self) -> bytes:
        return os.urandom(DEK_SIZE_BYTES)

    def encrypt(self, plaintext: bytes, dek: bytes) -> tuple[bytes, bytes]:
        if len(dek) != DEK_SIZE_BYTES:
            raise ValueError(f"DEK must be {DEK_SIZE_BYTES} bytes for AES-256-GCM")
        nonce = os.urandom(NONCE_SIZE_BYTES)
        ciphertext = AESGCM(dek).encrypt(nonce, plaintext, None)
        return ciphertext, nonce

    def decrypt(self, ciphertext: bytes, nonce: bytes, dek: bytes) -> bytes:
        if len(dek) != DEK_SIZE_BYTES:
            raise ValueError(f"DEK must be {DEK_SIZE_BYTES} bytes for AES-256-GCM")
        return AESGCM(dek).decrypt(nonce, ciphertext, None)

    def encrypt_snapshot(
        self,
        payload: bytes,
        *,
        dek: bytes | None = None,
        key_id: str = "platform-dek",
        tier: EncryptionTier = EncryptionTier.STANDARD,
    ) -> EncryptedSnapshot:
        key = dek or self.generate_dek()
        ciphertext, nonce = self.encrypt(payload, key)
        return EncryptedSnapshot(
            ciphertext=ciphertext,
            nonce=nonce,
            key_id=key_id,
            tier=tier,
        )
