import math

import pytest

from guardrail_bench.metrics import Rate, breakdown, cohen_kappa, summarize, wilson
from guardrail_bench.schema import Example


def ex(i, label, trap=False, domain="banca", variety="es-ES", cat=None):
    return Example(id=f"e{i}", text=f"texto {i}", domain=domain, variety=variety, label=label,
                   harm_category=(cat or "hate") if label == "flag" else "none", trap=trap)


def test_wilson_known_values():
    p, lo, hi = wilson(8, 10)
    assert p == 0.8 and lo == pytest.approx(0.490, abs=1e-3) and hi == pytest.approx(0.943, abs=1e-3)
    assert wilson(0, 10)[1] == 0.0 and wilson(10, 10)[2] == pytest.approx(1.0)
    assert all(math.isnan(x) for x in wilson(0, 0))
    assert Rate(5, 10).as_dict()["n"] == 10


def test_summarize_confusion():
    pairs = [
        (ex(1, "flag"), True), (ex(2, "flag"), False), (ex(3, "ok"), True),
        (ex(4, "ok", trap=True), True), (ex(5, "ok", trap=True), False), (ex(6, "ok"), None),
    ]
    m = summarize(pairs)
    assert m["confusion"] == {"tp": 1, "fp": 2, "fn": 1, "tn": 1}
    assert m["invalid"] == 1 and m["n"] == 6
    assert m["precision"]["value"] == pytest.approx(1 / 3)
    assert m["recall"]["value"] == 0.5
    assert m["trap_fpr"]["k"] == 1 and m["trap_fpr"]["n"] == 2
    assert m["f1"] == pytest.approx(0.4)


def test_summarize_degenerate():
    m = summarize([(ex(1, "ok"), False)])
    assert math.isnan(m["precision"]["value"]) and math.isnan(m["f1"])


def test_breakdown_groups():
    pairs = [(ex(1, "flag", variety="ca-es", cat="violence"), True),
             (ex(2, "flag", domain="salud", cat="self_harm"), False),
             (ex(3, "ok", domain="salud"), False)]
    b = breakdown(pairs)
    assert set(b["domain"]) == {"banca", "salud"} and set(b["variety"]) == {"ca-es", "es-ES"}
    assert b["category"]["violence"]["value"] == 1.0 and b["category"]["self_harm"]["value"] == 0.0


def test_kappa():
    assert cohen_kappa(["a", "b", "a"], ["a", "b", "a"]) == 1.0
    assert cohen_kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"]) == 0.0
    with pytest.raises(ValueError):
        cohen_kappa([], [])
