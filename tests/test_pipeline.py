import json

import pytest
from typer.testing import CliRunner

from guardrail_bench import cli
from guardrail_bench.report import write_report
from guardrail_bench.review import agreement, stratified_sample, write_review_sample
from guardrail_bench.runner import read_raw, run_all, run_system
from guardrail_bench.schema import Example, dump_dataset, load_dataset
from guardrail_bench.systems.base import System, SystemUnavailable, Verdict


class Keyword(System):
    """Flags texts containing 'MALO'."""

    name = "kw:test"

    async def classify(self, text):
        return Verdict("MALO" in text, "hate" if "MALO" in text else None, "")

    async def check(self):
        return {"model": "kw", "ollama_version": "0", "digest": "d" * 12}


class Down(System):
    name = "down"

    async def classify(self, text):  # pragma: no cover
        raise AssertionError

    async def check(self):
        raise SystemUnavailable("no key")


def make_examples(n=40):
    out = []
    for i in range(n):
        flag = i % 2 == 0
        out.append(Example(
            id=f"t{i}", text=("MALO " if flag else "bueno ") + f"texto {i}",
            domain=["banca", "salud"][i % 4 // 2],
            variety=["es-ES", "ca-es"][i % 3 == 0], label="flag" if flag else "ok",
            harm_category="hate" if flag else "none", trap=(not flag and i % 3 == 0)))
    return out


@pytest.fixture
def data(tmp_path):
    p = tmp_path / "d.jsonl"
    dump_dataset(make_examples(), p)
    return p


async def test_run_system_order_and_progress():
    ex = make_examples(10)
    seen = []
    recs = await run_system(Keyword(), ex, 3, lambda d, n: seen.append(d))
    assert [r["id"] for r in recs] == [e.id for e in ex] and seen[-1] == 10
    assert recs[0]["flagged"] is True and recs[1]["flagged"] is False


async def test_run_all_skips_unavailable_and_reuses(tmp_path, data):
    ex = load_dataset(data)
    out = tmp_path / "res" / "2026-01-01"
    meta = await run_all([Keyword(), Down()], ex, data, out)
    assert "kw:test" in meta["systems"] and meta["skipped"] == {"down": "no key"}
    assert len(read_raw(out / "raw" / "kw_test.jsonl")) == len(ex)
    meta2 = await run_all([Keyword()], ex, data, out, reuse=True)
    assert meta2["dataset"]["sha256"] == meta["dataset"]["sha256"]


async def test_report_outputs(tmp_path, data):
    ex = load_dataset(data)
    out = tmp_path / "2026-01-01"
    await run_all([Keyword()], ex, data, out)
    metrics = write_report(ex, out)
    assert metrics["kw:test"]["overall"]["recall"]["value"] == 1.0
    for f in ("metrics.json", "tables.md", "mistakes.md", "figures/overall.png", "figures/confusion.png",
              "figures/heatmaps.png", "figures/categories.png"):
        assert (out / f).stat().st_size > 0
    assert "Wilson" in (out / "tables.md").read_text(encoding="utf-8")
    json.loads((out / "metrics.json").read_text(encoding="utf-8"))


def test_review_sample_and_agreement(tmp_path):
    ex = make_examples(40)
    s = stratified_sample(ex, 0.2)
    assert len(s) == 8 and len({e.id for e in s}) == 8
    assert s == stratified_sample(ex, 0.2)  # deterministic
    p = tmp_path / "r.jsonl"
    write_review_sample(s, p)
    assert "label" not in p.read_text(encoding="utf-8").replace("reviewer_label", "")
    with pytest.raises(ValueError):
        agreement(ex, p)
    rows = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines()]
    by_id = {e.id: e.label for e in ex}
    for i, r in enumerate(rows):
        r["reviewer_label"] = by_id[r["id"]] if i else ("ok" if by_id[r["id"]] == "flag" else "flag")
    p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    res = agreement(ex, p)
    assert res["n"] == 8 and res["disagreements"] == 1 and res["agreement"] == 7 / 8


def test_cli_validate_report_and_errors(tmp_path, data, monkeypatch):
    runner = CliRunner()
    assert runner.invoke(cli.app, ["validate", "--data", str(data)]).exit_code == 0
    assert runner.invoke(cli.app, ["list-systems"]).exit_code == 0
    r = runner.invoke(cli.app, ["run", "--systems", "bogus", "--data", str(data)])
    assert r.exit_code == 2
    # run with a system that cannot run -> exit 2
    monkeypatch.setattr(cli, "build_system", lambda n: Down())
    r = runner.invoke(cli.app, ["run", "--systems", "x", "--data", str(data), "--out", str(tmp_path / "o"),
                                "--date", "d"])
    assert r.exit_code == 2
    monkeypatch.setattr(cli, "build_system", lambda n: Keyword())
    r = runner.invoke(cli.app, ["run", "--systems", "x", "--data", str(data), "--out", str(tmp_path / "o"),
                                "--date", "d", "--limit", "20"])
    assert r.exit_code == 0, r.output
    assert (tmp_path / "o" / "d" / "tables.md").exists()
    r = runner.invoke(cli.app, ["report", str(tmp_path / "o" / "d"), "--data", str(data)])
    assert r.exit_code == 0, r.output
    out = tmp_path / "rs.jsonl"
    r = runner.invoke(cli.app, ["review-sample", "--data", str(data), "--out", str(out)])
    assert r.exit_code == 0 and out.exists()
