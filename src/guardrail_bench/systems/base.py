"""Moderation system interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


class SystemUnavailable(RuntimeError):
    """The system cannot run (missing key, model not installed). Never triggers a download."""


@dataclass
class Verdict:
    flagged: bool | None  # None = unparseable / failed call (reported separately, excluded from metrics)
    category: str | None = None
    raw: str = ""
    latency_ms: float = 0.0
    error: str | None = None


class System(ABC):
    name: str

    @abstractmethod
    async def classify(self, text: str) -> Verdict: ...

    async def check(self) -> dict[str, Any]:
        """Verify the system can run and return version metadata. Raise SystemUnavailable otherwise."""
        return {}

    async def aclose(self) -> None:  # pragma: no cover - trivial
        return None
