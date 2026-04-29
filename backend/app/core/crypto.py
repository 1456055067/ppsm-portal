"""AES-GCM at-rest encryption for firewall credentials and other secrets.

Implements SC-12 / SC-13. The key is derived from PPSM_ENCRYPTION_KEY which
must be sourced from a secret store (Vault, KMS, SealedSecrets) in production.
The portal never stores plaintext device credentials.
"""
from __future__ import annotations

import base64
import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings


def _key() -> bytes:
    raw = get_settings().encryption_key.encode("utf-8")
    # Derive a 32-byte key via SHA-256 so any provided key length works.
    return hashlib.sha256(raw).digest()


def encrypt(plaintext: str, *, aad: str = "") -> str:
    """Encrypt and return base64(nonce || ciphertext)."""
    if plaintext is None:
        raise ValueError("plaintext required")
    aes = AESGCM(_key())
    nonce = os.urandom(12)
    ct = aes.encrypt(nonce, plaintext.encode("utf-8"), aad.encode("utf-8") or None)
    return base64.b64encode(nonce + ct).decode("ascii")


def decrypt(token: str, *, aad: str = "") -> str:
    raw = base64.b64decode(token)
    nonce, ct = raw[:12], raw[12:]
    aes = AESGCM(_key())
    return aes.decrypt(nonce, ct, aad.encode("utf-8") or None).decode("utf-8")
