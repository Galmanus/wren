"""Canonical JSON serialization and content hashing.

A constitution's identity is its hash; that hash must be identical on any
machine regardless of how the JSON happened to be ordered or spaced. Canonical
form: keys sorted, no insignificant whitespace, UTF-8, non-ASCII preserved.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any


def canon(obj: Any) -> bytes:
    """Return the canonical UTF-8 JSON encoding of ``obj``."""
    return json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def chash(obj: Any) -> str:
    """Return ``"sha256:<hexdigest>"`` of the canonical encoding of ``obj``."""
    return "sha256:" + hashlib.sha256(canon(obj)).hexdigest()
