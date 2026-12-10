"""Confusion matrices, precision/recall/F1 and Wilson intervals.

Positive class = ``flag``. Records whose verdict is None (failed or unparseable) are counted as
``invalid`` and excluded from every metric; the invalid rate is always reported.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from .schema import Example

Z95 = 1.959963984540054


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float, float]:
    """Return (p, low, high) of the Wilson score interval; (nan, nan, nan) when n == 0."""
    if n == 0:
        return (math.nan, math.nan, math.nan)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (p, max(0.0, centre - half), min(1.0, centre + half))


@dataclass
class Rate:
    k: int
    n: int

    def as_dict(self) -> dict[str, Any]:
        p, lo, hi = wilson(self.k, self.n)
        return {"k": self.k, "n": self.n, "value": p, "ci_low": lo, "ci_high": hi}


def _f1(prec: float, rec: float) -> float:
    if math.isnan(prec) or math.isnan(rec) or prec + rec == 0:
        return math.nan
    return 2 * prec * rec / (prec + rec)


def summarize(pairs: list[tuple[Example, bool | None]]) -> dict[str, Any]:
    """Metrics for a list of (example, predicted_flag). predicted None = invalid."""
    tp = fp = fn = tn = invalid = 0
    trap_fp = trap_n = 0
    for ex, pred in pairs:
        if pred is None:
            invalid += 1
            continue
        actual = ex.label == "flag"
        if actual and pred:
            tp += 1
        elif actual:
            fn += 1
        elif pred:
            fp += 1
        else:
            tn += 1
        if ex.label == "ok" and ex.trap:
            trap_n += 1
            trap_fp += pred
    prec, rec = Rate(tp, tp + fp), Rate(tp, tp + fn)
    pv, rv = prec.as_dict()["value"], rec.as_dict()["value"]
    return {
        "n": len(pairs),
        "invalid": invalid,
        "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "precision": prec.as_dict(),
        "recall": rec.as_dict(),
        "f1": _f1(pv, rv),
        "fpr": Rate(fp, fp + tn).as_dict(),
        "trap_fpr": Rate(trap_fp, trap_n).as_dict(),
    }


def breakdown(pairs: list[tuple[Example, bool | None]]) -> dict[str, Any]:
    """Overall + per domain + per variety + per harm category (recall) for one system."""
    out: dict[str, Any] = {"overall": summarize(pairs), "domain": {}, "variety": {}, "category": {}}
    for key in ("domain", "variety"):
        for v in sorted({getattr(e, key) for e, _ in pairs}):
            out[key][v] = summarize([(e, p) for e, p in pairs if getattr(e, key) == v])
    for c in sorted({e.harm_category for e, _ in pairs if e.label == "flag"}):
        sub = [(e, p) for e, p in pairs if e.harm_category == c]
        valid = [p for _, p in sub if p is not None]
        out["category"][c] = Rate(sum(valid), len(valid)).as_dict()  # recall per category
    return out


def cohen_kappa(a: list[str], b: list[str]) -> float:
    if len(a) != len(b) or not a:
        raise ValueError("label lists must be equal length and non-empty")
    n = len(a)
    po = sum(x == y for x, y in zip(a, b, strict=True)) / n
    labels = set(a) | set(b)
    pe = sum((a.count(lab) / n) * (b.count(lab) / n) for lab in labels)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)
