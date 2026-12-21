"""Signature verification for catalog publishers, without local private keys."""

from __future__ import annotations

import base64

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from handler.metadata_catalog.package import CatalogPackageError


def verify_ed25519_signature(
    *, manifest_bytes: bytes, signature_b64: str, trusted_public_key_b64: str | None
) -> None:
    """Verify a configured publisher key, never a package-supplied key."""
    if not trusted_public_key_b64:
        raise CatalogPackageError("official catalog trust is not configured")
    try:
        key = Ed25519PublicKey.from_public_bytes(
            base64.b64decode(trusted_public_key_b64, validate=True)
        )
        signature = base64.b64decode(signature_b64, validate=True)
        key.verify(signature, manifest_bytes)
    except (ValueError, InvalidSignature) as error:
        raise CatalogPackageError("catalog publisher signature is invalid") from error
