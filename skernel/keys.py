"""Ed25519 authorship keys.

The lineage is extended only by the constitutionally designated author. Keys
are handled in portable forms: private key as PKCS8 PEM bytes, public key and
signatures as ``"ed25519:<hex>"`` strings that live inside the JSON spec.
"""
from __future__ import annotations

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

_PREFIX = "ed25519:"


def generate_keypair() -> tuple[bytes, str]:
    """Return ``(private_pem_bytes, public_str)`` for a fresh Ed25519 key."""
    priv = Ed25519PrivateKey.generate()
    pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    return pem, _pub_str(priv.public_key())


def public_of(private_pem: bytes) -> str:
    """Derive the ``"ed25519:<hex>"`` public key from a private PEM."""
    priv = serialization.load_pem_private_key(private_pem, password=None)
    return _pub_str(priv.public_key())


def sign(private_pem: bytes, message: bytes) -> str:
    """Sign ``message`` with the private PEM, returning ``"ed25519:<hex>"``."""
    priv = serialization.load_pem_private_key(private_pem, password=None)
    return _PREFIX + priv.sign(message).hex()


def verify(public_str: str, message: bytes, signature: str) -> bool:
    """Return True iff ``signature`` is a valid Ed25519 signature of
    ``message`` under ``public_str``. Never raises: malformed input is False."""
    try:
        pub = _load_pub(public_str)
        raw = bytes.fromhex(signature[len(_PREFIX):]) if signature.startswith(_PREFIX) else b""
        if not raw:
            return False
        pub.verify(raw, message)
        return True
    except (InvalidSignature, ValueError, IndexError):
        return False


def _pub_str(pub: Ed25519PublicKey) -> str:
    raw = pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return _PREFIX + raw.hex()


def _load_pub(public_str: str) -> Ed25519PublicKey:
    if not public_str.startswith(_PREFIX):
        raise ValueError("not an ed25519 public key")
    raw = bytes.fromhex(public_str[len(_PREFIX):])
    return Ed25519PublicKey.from_public_bytes(raw)
