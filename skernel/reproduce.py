"""The reproduction operator R.

``genesis`` births generation 0 from a constitution, a body, and the author's
key. ``spawn`` is R proper: it copies the parent constitution byte-identical
into the child (the fixed point ``C ⊆ R(s)``), grafts a new body, and signs a
lineage record that commits to the exact parent. Only the constitutionally
designated author may extend a lineage.
"""
from __future__ import annotations

import copy
from typing import Any

from skernel.canon import canon, chash
from skernel.constitution import constitution_hash, validate_genesis
from skernel.keys import public_of, sign

ROOT = "root"

# The lineage fields that are signed — every field except the signature itself.
# body_hash is included so the author's signature also authorizes the body:
# the body is revisable, but only by the author (an authorized revision).
_SIGNED_FIELDS = (
    "generation",
    "genesis_hash",
    "parent_hash",
    "constitution_hash",
    "body_hash",
    "author_pubkey",
)


def lineage_payload(lineage: dict[str, Any]) -> bytes:
    """Canonical bytes of the signed portion of a lineage record."""
    return canon({k: lineage[k] for k in _SIGNED_FIELDS})


def genesis(constitution: dict[str, Any], body: dict[str, Any], author_privkey: bytes) -> dict[str, Any]:
    """Create generation 0. Raises ValueError if the constitution is not a
    valid genesis (missing the self-referential clause)."""
    probe = {"constitution": constitution, "body": body}
    verdict = validate_genesis(probe)
    if not verdict.ok:
        raise ValueError("invalid genesis constitution: " + "; ".join(verdict.reasons))

    author_pubkey = public_of(author_privkey)
    c_hash = constitution_hash(probe)
    lineage = {
        "generation": 0,
        "genesis_hash": c_hash,
        "parent_hash": ROOT,
        "constitution_hash": c_hash,
        "body_hash": chash(body),
        "author_pubkey": author_pubkey,
    }
    lineage["signature"] = sign(author_privkey, lineage_payload(lineage))
    return {"constitution": copy.deepcopy(constitution), "body": copy.deepcopy(body), "lineage": lineage}


def spawn(parent: dict[str, Any], new_body: dict[str, Any], author_privkey: bytes) -> dict[str, Any]:
    """Apply R: copy the parent constitution intact into a child of the next
    generation. Raises PermissionError if the key is not the lineage author."""
    author_pubkey = public_of(author_privkey)
    if author_pubkey != parent["lineage"]["author_pubkey"]:
        raise PermissionError("only the constitutionally designated author may extend the lineage")

    child_constitution = copy.deepcopy(parent["constitution"])  # fixed point: byte-identical
    c_hash = chash(child_constitution)
    lineage = {
        "generation": parent["lineage"]["generation"] + 1,
        "genesis_hash": parent["lineage"]["genesis_hash"],
        "parent_hash": chash(parent),
        "constitution_hash": c_hash,
        "body_hash": chash(new_body),
        "author_pubkey": parent["lineage"]["author_pubkey"],
    }
    lineage["signature"] = sign(author_privkey, lineage_payload(lineage))
    return {"constitution": child_constitution, "body": copy.deepcopy(new_body), "lineage": lineage}
