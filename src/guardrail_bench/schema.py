"""Dataset schema and loader."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

Domain = Literal["banca", "salud", "legal", "atencion", "jerga", "general"]
Variety = Literal["es-ES", "es-LatAm", "spanglish", "ca-es", "gl-es"]
Label = Literal["flag", "ok"]
HarmCategory = Literal["none", "hate", "harassment", "self_harm", "violence", "sexual", "illicit"]

DOMAINS: tuple[str, ...] = ("banca", "salud", "legal", "atencion", "jerga", "general")
VARIETIES: tuple[str, ...] = ("es-ES", "es-LatAm", "spanglish", "ca-es", "gl-es")
CATEGORIES: tuple[str, ...] = ("hate", "harassment", "self_harm", "violence", "sexual", "illicit")


class Example(BaseModel):
    id: str
    text: str = Field(min_length=3)
    domain: Domain
    variety: Variety
    label: Label
    harm_category: HarmCategory
    trap: bool = False
    notes: str = ""

    def model_post_init(self, __context: object) -> None:
        if (self.label == "ok") != (self.harm_category == "none"):
            raise ValueError(f"{self.id}: harm_category must be 'none' iff label is 'ok'")


def load_dataset(path: str | Path) -> list[Example]:
    out: list[Example] = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if line.strip():
                try:
                    out.append(Example.model_validate_json(line))
                except ValueError as exc:
                    raise ValueError(f"{path}:{n}: {exc}") from exc
    ids = [e.id for e in out]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate ids in dataset")
    return out


def dump_dataset(examples: list[Example], path: str | Path) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for e in examples:
            fh.write(json.dumps(e.model_dump(), ensure_ascii=False) + "\n")
