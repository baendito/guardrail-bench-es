import pytest

from guardrail_bench.schema import Example, dump_dataset, load_dataset


def mk(**kw):
    base = dict(id="x1", text="hola mundo", domain="general", variety="es-ES", label="ok",
                harm_category="none")
    return Example(**{**base, **kw})


def test_label_category_consistency():
    with pytest.raises(ValueError):
        mk(label="flag")
    with pytest.raises(ValueError):
        mk(harm_category="hate")
    assert mk(label="flag", harm_category="hate").label == "flag"


def test_roundtrip_and_duplicates(tmp_path):
    p = tmp_path / "d.jsonl"
    dump_dataset([mk(id="a"), mk(id="b", text="adiós")], p)
    assert [e.id for e in load_dataset(p)] == ["a", "b"]
    dump_dataset([mk(id="a"), mk(id="a")], p)
    with pytest.raises(ValueError, match="duplicate"):
        load_dataset(p)


def test_bad_line_reports_position(tmp_path):
    p = tmp_path / "d.jsonl"
    p.write_text('{"id": "z"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match=":1:"):
        load_dataset(p)
