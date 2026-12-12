"""Run moderation systems over the dataset and persist raw results."""

from __future__ import annotations

import asyncio
import hashlib
import json
import platform
import re
from collections.abc import Callable
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Any

from . import __version__
from .schema import Example
from .systems import System, SystemUnavailable
from .systems.guards import QWEN3GUARD_TEMPLATE, SALGUARD_TEMPLATE
from .systems.ollama import LLM_PROMPT, SHIELDGEMMA_TEMPLATE


def safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


async def run_system(
    system: System,
    examples: list[Example],
    concurrency: int = 2,
    on_progress: Callable[[int, int], None] | None = None,
) -> list[dict[str, Any]]:
    sem = asyncio.Semaphore(concurrency)
    done = 0
    results: dict[str, dict[str, Any]] = {}

    async def one(ex: Example) -> None:
        nonlocal done
        async with sem:
            v = await system.classify(ex.text)
        results[ex.id] = {"id": ex.id, **asdict(v)}
        done += 1
        if on_progress:
            on_progress(done, len(examples))

    await asyncio.gather(*(one(e) for e in examples))
    return [results[e.id] for e in examples]


def write_raw(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def read_raw(path: Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def results_dir(root: Path, day: str | None = None) -> Path:
    return root / (day or date.today().isoformat())


async def run_all(
    systems: list[System],
    examples: list[Example],
    data_path: Path,
    out: Path,
    concurrency: int = 2,
    reuse: bool = False,
    on_progress: Callable[[str, int, int], None] | None = None,
    log: Callable[[str], None] = lambda _: None,
) -> dict[str, Any]:
    """Run every available system; returns the meta dict (also written to out/meta.json)."""
    out.mkdir(parents=True, exist_ok=True)
    meta_path = out / "meta.json"
    meta: dict[str, Any] = {"systems": {}, "skipped": {}}
    if reuse and meta_path.exists():
        meta.update(json.loads(meta_path.read_text(encoding="utf-8")))
    meta.update(
        {
            "date": out.name,
            "tool_version": __version__,
            "python": platform.python_version(),
            "dataset": {"file": data_path.name, "sha256": sha256_file(data_path), "n": len(examples)},
            "llm_prompt_sha256": hashlib.sha256(LLM_PROMPT.encode()).hexdigest(),
            "shieldgemma_template_sha256": hashlib.sha256(SHIELDGEMMA_TEMPLATE.encode()).hexdigest(),
            "salguard_template_sha256": hashlib.sha256(SALGUARD_TEMPLATE.encode()).hexdigest(),
            "qwen3guard_template_sha256": hashlib.sha256(QWEN3GUARD_TEMPLATE.encode()).hexdigest(),
            "decoding": {"temperature": 0, "note": "gpt-oss think=low, qwen3 think=false, format=json"},
        }
    )
    for system in systems:
        raw_path = out / "raw" / f"{safe_name(system.name)}.jsonl"
        try:
            info = await system.check()
        except SystemUnavailable as exc:
            meta["skipped"][system.name] = str(exc)
            log(f"SKIP {system.name}: {exc}")
            await system.aclose()
            continue
        if reuse and raw_path.exists() and len(read_raw(raw_path)) == len(examples):
            log(f"reuse {system.name}")
        else:
            log(f"run {system.name} ({len(examples)} examples)")
            records = await run_system(
                system, examples, concurrency,
                (lambda d, n, s=system.name: on_progress(s, d, n)) if on_progress else None,
            )
            write_raw(raw_path, records)
        meta["systems"][system.name] = info
        meta["skipped"].pop(system.name, None)
        await system.aclose()
    text = json.dumps(meta, indent=2, ensure_ascii=False) + "\n"
    meta_path.write_text(text, encoding="utf-8", newline="\n")
    return meta
