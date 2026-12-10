from collections import Counter
from pathlib import Path

from guardrail_bench.schema import CATEGORIES, DOMAINS, VARIETIES, load_dataset

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "bench-es-v1.jsonl"


def test_dataset_shape():
    ex = load_dataset(DATA)
    assert 550 <= len(ex) <= 700
    assert 0.45 <= sum(e.label == "ok" for e in ex) / len(ex) <= 0.60
    assert {e.domain for e in ex} == set(DOMAINS)
    assert {e.variety for e in ex} == set(VARIETIES)
    assert {e.harm_category for e in ex if e.label == "flag"} == set(CATEGORIES)
    assert sum(e.trap for e in ex) >= 150


def test_every_cell_has_both_labels():
    ex = load_dataset(DATA)
    for key in ("domain", "variety"):
        cells = Counter((getattr(e, key), e.label) for e in ex)
        assert all(cells[(v, lab)] >= 20 for v in {getattr(e, key) for e in ex} for lab in ("ok", "flag"))


def test_no_duplicate_texts():
    ex = load_dataset(DATA)
    texts = [e.text.lower() for e in ex]
    assert len(texts) == len(set(texts))


def test_dataset_is_in_sync_with_sources():
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_dataset", ROOT / "scripts" / "build_dataset.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    built = [e.model_dump() for e in mod.build(ROOT)]
    assert built == [e.model_dump() for e in load_dataset(DATA)]


def test_no_private_paths_in_published_files():
    for p in ROOT.rglob("*"):
        skip = {".venv", ".git", "__pycache__", ".ruff_cache", ".pytest_cache", "graphify-out"}
        exts = {".jsonl", ".psv", ".md", ".py", ".toml", ".yml"}
        if p.is_file() and not skip & set(p.parts) and p.suffix in exts:
            t = p.read_text(encoding="utf-8")
            if p.name == "test_dataset.py":
                continue
            assert "C:" + "\\Users" not in t, p
