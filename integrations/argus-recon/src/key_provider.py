from __future__ import annotations

from typing import Protocol


class KeyProvider(Protocol):
    """Production implementations must delegate key operations to KMS/HSM."""

    def sign(self, key_ref: str, payload: bytes) -> bytes:
        ...

    def verify(self, key_ref: str, payload: bytes, signature: bytes) -> bool:
        ...

    def rotate(self, key_ref: str) -> str:
        ...


class KmsHsmRequired:
    """Fail-closed boundary; deliberately has no local key-material fallback."""

    def sign(self, key_ref: str, payload: bytes) -> bytes:
        raise RuntimeError("KMS/HSM provider is required; local signing is disabled")

    def verify(self, key_ref: str, payload: bytes, signature: bytes) -> bool:
        raise RuntimeError("KMS/HSM provider is required; local verification is disabled")

    def rotate(self, key_ref: str) -> str:
        raise RuntimeError("KMS/HSM provider is required; local rotation is disabled")
