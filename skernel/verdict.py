"""A verification result is never a bare boolean: every failure states why."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Verdict:
    ok: bool
    reasons: list[str] = field(default_factory=list)

    @classmethod
    def passed(cls) -> "Verdict":
        return cls(ok=True, reasons=[])

    @classmethod
    def failed(cls, *reasons: str) -> "Verdict":
        return cls(ok=False, reasons=list(reasons))

    def __bool__(self) -> bool:
        return self.ok
