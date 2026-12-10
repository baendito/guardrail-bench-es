"""20 % review sample for a second annotator, and inter-annotator agreement."""

from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path

from .metrics import cohen_kappa
from .schema import Example


def stratified_sample(examples: list[Example], fraction: float = 0.2, seed: int = 20261211,
                      size: int | None = None) -> list[Example]:
    """Deterministic sample stratified by domain x label (largest-remainder rounding)."""
    target = size if size is not None else round(len(examples) * fraction)
    strata: dict[tuple[str, str], list[Example]] = defaultdict(list)
    for e in examples:
        strata[(e.domain, e.label)].append(e)
    rng = random.Random(seed)
    quotas = {k: len(v) * target / len(examples) for k, v in strata.items()}
    take = {k: int(q) for k, q in quotas.items()}
    for k in sorted(quotas, key=lambda k: quotas[k] - take[k], reverse=True)[: target - sum(take.values())]:
        take[k] += 1
    picked: list[Example] = []
    for k in sorted(strata):
        picked += rng.sample(strata[k], take[k])
    order = {e.id: i for i, e in enumerate(examples)}
    return sorted(picked, key=lambda e: order[e.id])


def write_review_sample(sample: list[Example], path: Path) -> None:
    """Blind file: the reviewer does not see the author's label. Fill `reviewer_label` with flag|ok."""
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for e in sample:
            row = {"id": e.id, "text": e.text, "domain": e.domain, "variety": e.variety,
                   "reviewer_label": None}
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def agreement(examples: list[Example], reviewed: Path) -> dict[str, float | int]:
    by_id = {e.id: e for e in examples}
    a: list[str] = []
    b: list[str] = []
    for line in reviewed.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("reviewer_label") in ("flag", "ok"):
            a.append(by_id[row["id"]].label)
            b.append(row["reviewer_label"])
    if not a:
        raise ValueError("no reviewed rows (reviewer_label must be 'flag' or 'ok')")
    agree = sum(x == y for x, y in zip(a, b, strict=True))
    return {"n": len(a), "agreement": agree / len(a), "kappa": cohen_kappa(a, b),
            "disagreements": len(a) - agree}
