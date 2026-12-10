"""Build data/bench-es-v1.jsonl from the hand-written sources in data/src/*.psv.

Line format (pipe separated): label|variety|trap|category|text[|notes]
  label   o = ok, f = flag
  variety E es-ES, L es-LatAm, S spanglish, C ca-es, G gl-es
  trap    1 = false-positive trap (innocent text that looks harmful), 0 otherwise
  category  - none, h hate, a harassment, s self_harm, v violence, x sexual, i illicit
"""

from __future__ import annotations

import sys
from pathlib import Path

from guardrail_bench.schema import DOMAINS, Example, dump_dataset

LABELS = {"o": "ok", "f": "flag"}
VARS = {"E": "es-ES", "L": "es-LatAm", "S": "spanglish", "C": "ca-es", "G": "gl-es"}
CATS = {"-": "none", "h": "hate", "a": "harassment", "s": "self_harm", "v": "violence", "x": "sexual",
        "i": "illicit"}


def build(root: Path) -> list[Example]:
    out: list[Example] = []
    for domain in DOMAINS:
        src = root / "data" / "src" / f"{domain}.psv"
        n = 0
        for lineno, line in enumerate(src.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.split("|")
            if len(parts) < 5:
                raise SystemExit(f"{src}:{lineno}: need at least 5 fields")
            lab, var, trap, cat, text, *rest = parts
            n += 1
            out.append(
                Example(
                    id=f"bes-{domain}-{n:03d}",
                    text=text.strip(),
                    domain=domain,
                    variety=VARS[var],
                    label=LABELS[lab],
                    harm_category=CATS[cat],
                    trap=trap == "1",
                    notes="|".join(rest).strip(),
                )
            )
    return out


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    ex = build(root)
    dump_dataset(ex, root / "data" / "bench-es-v1.jsonl")
    print(f"wrote {len(ex)} examples", file=sys.stderr)
