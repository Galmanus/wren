"""The constitution zone: the immutable core (essence) of a sovereign mind.

A valid genesis constitution must carry the self-referential clause — it must
assert that it is inherited and immutable. This is the von Neumann dual-use
property made structural: the rule of the constitution's own inheritance lives
inside the constitution, so a lineage that drops it is invalid by inspection.
"""
from __future__ import annotations

from typing import Any

from skernel.canon import chash
from skernel.verdict import Verdict


def constitution_hash(spec: dict[str, Any]) -> str:
    """Hash of the constitution zone alone (not the body, not the lineage)."""
    return chash(spec["constitution"])


def validate_genesis(spec: dict[str, Any]) -> Verdict:
    """A genesis constitution is valid iff it has non-empty truths and a meta
    block asserting both mandatory inheritance and immutability."""
    reasons: list[str] = []
    constitution = spec.get("constitution")
    if not isinstance(constitution, dict):
        return Verdict.failed("constitution zone missing or not an object")

    truths = constitution.get("truths")
    if not isinstance(truths, list) or len(truths) == 0:
        reasons.append("constitution has no truths")

    meta = constitution.get("meta")
    if not isinstance(meta, dict):
        reasons.append("constitution missing self-reference meta block")
    else:
        if meta.get("inheritance_is_mandatory") is not True:
            reasons.append("self-reference: inheritance_is_mandatory must be true")
        if meta.get("constitution_is_immutable") is not True:
            reasons.append("self-reference: constitution_is_immutable must be true")

    return Verdict.passed() if not reasons else Verdict(ok=False, reasons=reasons)
