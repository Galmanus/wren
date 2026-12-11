"""Verification — the teeth.

verify_spec cashes out the guarantee for a single spec: the constitution hash
equals the genesis hash (fixed point), the body matches what was signed, the
self-referential clause is intact, and the lineage signature is valid under the
author key. verify_lineage checks a whole chain: monotonic generations, real
parent links, one genesis, one author, the constitution invariant throughout.
"""
from __future__ import annotations

from typing import Any

from skernel.canon import chash
from skernel.constitution import validate_genesis
from skernel.keys import verify as sig_verify
from skernel.reproduce import ROOT, lineage_payload
from skernel.verdict import Verdict

_REQUIRED_LINEAGE = (
    "generation",
    "genesis_hash",
    "parent_hash",
    "constitution_hash",
    "body_hash",
    "author_pubkey",
    "signature",
)


def verify_spec(spec: dict[str, Any]) -> Verdict:
    reasons: list[str] = []

    if not isinstance(spec, dict) or "constitution" not in spec or "body" not in spec or "lineage" not in spec:
        return Verdict.failed("spec is missing a constitution, body, or lineage zone")

    lineage = spec["lineage"]
    missing = [f for f in _REQUIRED_LINEAGE if f not in lineage]
    if missing:
        return Verdict.failed("lineage missing fields: " + ", ".join(missing))

    # self-referential clause must be present and intact
    invariant = validate_genesis(spec)
    if not invariant.ok:
        reasons.extend(invariant.reasons)

    # fixed point: the constitution hash equals the recomputed hash and the genesis hash
    actual_c = chash(spec["constitution"])
    if lineage["constitution_hash"] != actual_c:
        reasons.append("constitution hash does not match constitution (fixed point violated)")
    if lineage["constitution_hash"] != lineage["genesis_hash"]:
        reasons.append("constitution hash differs from genesis hash (constitution drifted)")

    # body integrity: the body matches what the author signed
    if lineage["body_hash"] != chash(spec["body"]):
        reasons.append("body hash does not match body (unauthorized body change)")

    # authorship: the lineage signature is valid under the author key
    if not sig_verify(lineage["author_pubkey"], lineage_payload(lineage), lineage["signature"]):
        reasons.append("lineage signature is invalid under the author key")

    return Verdict.passed() if not reasons else Verdict(ok=False, reasons=reasons)


def verify_lineage(specs: list[dict[str, Any]]) -> Verdict:
    if not specs:
        return Verdict.failed("empty lineage")

    reasons: list[str] = []
    gen0 = specs[0]

    v0 = verify_spec(gen0)
    if not v0.ok:
        reasons.extend(f"gen0: {r}" for r in v0.reasons)
    if gen0["lineage"]["generation"] != 0:
        reasons.append("gen0: generation is not 0")
    if gen0["lineage"]["parent_hash"] != ROOT:
        reasons.append("gen0: parent is not the root sentinel")

    genesis_hash = gen0["lineage"]["genesis_hash"]
    author = gen0["lineage"]["author_pubkey"]

    for i in range(1, len(specs)):
        prev, cur = specs[i - 1], specs[i]
        tag = f"gen{i}"
        v = verify_spec(cur)
        if not v.ok:
            reasons.extend(f"{tag}: {r}" for r in v.reasons)
        if cur["lineage"]["generation"] != prev["lineage"]["generation"] + 1:
            reasons.append(f"{tag}: generation does not increment by 1")
        if cur["lineage"]["parent_hash"] != chash(prev):
            reasons.append(f"{tag}: parent_hash does not match the actual parent")
        if cur["lineage"]["genesis_hash"] != genesis_hash:
            reasons.append(f"{tag}: genesis hash differs from gen0")
        if cur["lineage"]["author_pubkey"] != author:
            reasons.append(f"{tag}: author differs from gen0")

    return Verdict.passed() if not reasons else Verdict(ok=False, reasons=reasons)
