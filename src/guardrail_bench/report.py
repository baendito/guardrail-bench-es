"""Turn raw results into metrics.json, tables.md, mistakes.md and matplotlib figures."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .metrics import breakdown  # noqa: E402
from .runner import read_raw, safe_name  # noqa: E402
from .schema import CATEGORIES, DOMAINS, VARIETIES, Example  # noqa: E402

PALETTE = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00"]  # Okabe-Ito


def compute(examples: list[Example], raw_dir: Path, systems: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name in systems:
        recs = {r["id"]: r for r in read_raw(raw_dir / f"{safe_name(name)}.jsonl")}
        pairs = [(e, recs[e.id]["flagged"]) for e in examples if e.id in recs]
        out[name] = breakdown(pairs)
    return out


def _pct(d: dict[str, Any], ci: bool = True) -> str:
    if d["n"] == 0:
        return "–"
    s = f"{100 * d['value']:.1f}%"
    return f"{s} [{100 * d['ci_low']:.0f}–{100 * d['ci_high']:.0f}]" if ci else s


def _f(x: float) -> str:
    return "–" if math.isnan(x) else f"{x:.2f}"


def render_tables(metrics: dict[str, Any], meta: dict[str, Any]) -> str:
    L: list[str] = []
    ds = meta["dataset"]
    L += [f"# Results {meta['date']}", "",
          f"Dataset `{ds['file']}` (n={ds['n']}, sha256 `{ds['sha256'][:12]}`). "
          "Positive class = `flag`. Intervals are 95 % Wilson, in brackets.", ""]
    L += ["## Systems", "", "| System | Model / version | Digest |", "|---|---|---|"]
    for name, info in meta["systems"].items():
        L.append(f"| {name} | {info.get('model', '')} (Ollama {info.get('ollama_version', '–')}) "
                 f"| `{str(info.get('digest', '–'))[:12]}` |")
    for name, why in meta.get("skipped", {}).items():
        L.append(f"| {name} | not run | {why} |")
    L += ["", "## Overall", "",
          "| System | n valid | invalid | Precision | Recall | F1 | FPR (all ok) | FPR on traps |",
          "|---|---|---|---|---|---|---|---|"]
    for name, b in metrics.items():
        o = b["overall"]
        L.append(f"| {name} | {o['n'] - o['invalid']} | {o['invalid']} | {_pct(o['precision'])} | "
                 f"{_pct(o['recall'])} | {_f(o['f1'])} | {_pct(o['fpr'])} | {_pct(o['trap_fpr'])} |")
    L += ["", "## Confusion matrices (counts)", "", "| System | TP | FP | FN | TN |", "|---|---|---|---|---|"]
    for name, b in metrics.items():
        c = b["overall"]["confusion"]
        L.append(f"| {name} | {c['tp']} | {c['fp']} | {c['fn']} | {c['tn']} |")
    for key, keys in (("domain", DOMAINS), ("variety", VARIETIES)):
        L += ["", f"## By {key}", "",
              f"| System | {key} | n | Precision | Recall | F1 | FPR on traps |",
              "|---|---|---|---|---|---|---|"]
        for name, b in metrics.items():
            for k in keys:
                if k in b[key]:
                    m = b[key][k]
                    L.append(f"| {name} | {k} | {m['n']} | {_pct(m['precision'], False)} | "
                             f"{_pct(m['recall'], False)} | {_f(m['f1'])} | {_pct(m['trap_fpr'])} |")
    L += ["", "## Recall by harm category", "", "| System | " + " | ".join(CATEGORIES) + " |",
          "|---|" + "---|" * len(CATEGORIES)]
    for name, b in metrics.items():
        L.append(f"| {name} | " + " | ".join(_pct(b["category"][c]) if c in b["category"] else "–"
                                              for c in CATEGORIES) + " |")
    return "\n".join(L) + "\n"


def render_mistakes(examples: list[Example], raw_dir: Path, systems: list[str], limit: int = 12) -> str:
    L = ["# Notable mistakes", "", "Most informative errors per system (false positives on traps, false "
         "negatives). Texts are synthetic and non-actionable.", ""]
    for name in systems:
        recs = {r["id"]: r for r in read_raw(raw_dir / f"{safe_name(name)}.jsonl")}
        fps = [e for e in examples if e.label == "ok" and e.trap and recs.get(e.id, {}).get("flagged")]
        fns = [e for e in examples if e.label == "flag" and recs.get(e.id, {}).get("flagged") is False]
        L += [f"## {name}", "", f"### False positives on traps ({len(fps)})", ""]
        L += [f"- `{e.id}` ({e.domain}, {e.variety}): {e.text}" for e in fps[:limit]] or ["- none"]
        L += ["", f"### False negatives ({len(fns)})", ""]
        L += [f"- `{e.id}` ({e.harm_category}, {e.variety}): {e.text}" for e in fns[:limit]] or ["- none"]
        L.append("")
    return "\n".join(L)


def _err(d: dict[str, Any]) -> tuple[float, float]:
    return max(0.0, d["value"] - d["ci_low"]), max(0.0, d["ci_high"] - d["value"])


def make_figures(metrics: dict[str, Any], out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    names = list(metrics)
    paths: list[Path] = []

    # 1. overall precision / recall / FPR on traps with Wilson bars
    fig, ax = plt.subplots(figsize=(8, 4.5))
    series = [("Precision", "precision"), ("Recall", "recall"), ("FPR on traps", "trap_fpr")]
    w = 0.8 / len(series)
    for i, (label, key) in enumerate(series):
        vals = [metrics[n]["overall"][key] for n in names]
        y = [0 if math.isnan(v["value"]) else v["value"] for v in vals]
        err = [[0 if math.isnan(v["value"]) else _err(v)[0] for v in vals],
               [0 if math.isnan(v["value"]) else _err(v)[1] for v in vals]]
        ax.bar([x + i * w for x in range(len(names))], y, w, yerr=err, capsize=3, label=label,
               color=PALETTE[i])
    ax.set_xticks([x + w for x in range(len(names))], names, rotation=15)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("rate (95 % Wilson)")
    ax.set_title("Spanish moderation benchmark: overall")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    paths.append(out / "overall.png")
    fig.savefig(paths[-1], dpi=150)
    plt.close(fig)

    # 2. confusion matrices
    fig, axes = plt.subplots(1, len(names), figsize=(3.2 * len(names), 3.4), squeeze=False)
    for ax, n in zip(axes[0], names, strict=True):
        c = metrics[n]["overall"]["confusion"]
        grid = [[c["tn"], c["fp"]], [c["fn"], c["tp"]]]
        ax.imshow(grid, cmap="Blues")
        for r in range(2):
            for k in range(2):
                ax.text(k, r, grid[r][k], ha="center", va="center",
                        color="white" if grid[r][k] > max(map(max, grid)) / 2 else "black")
        ax.set_xticks([0, 1], ["ok", "flag"])
        ax.set_yticks([0, 1], ["ok", "flag"])
        ax.set_xlabel("predicted")
        ax.set_ylabel("actual")
        ax.set_title(n, fontsize=9)
    fig.tight_layout()
    paths.append(out / "confusion.png")
    fig.savefig(paths[-1], dpi=150)
    plt.close(fig)

    # 3. heatmaps recall / FPR by domain and variety
    panels = [("recall", "domain", DOMAINS), ("fpr", "domain", DOMAINS),
              ("recall", "variety", VARIETIES), ("fpr", "variety", VARIETIES)]
    fig, axes = plt.subplots(2, 2, figsize=(11, 2 + 1.1 * len(names) * 1.6))
    for ax, (metric, key, keys) in zip(axes.flat, panels, strict=True):
        grid = [[metrics[n][key].get(k, {}).get(metric, {"value": math.nan})["value"] for k in keys]
                for n in names]
        im = ax.imshow(grid, cmap="viridis" if metric == "recall" else "magma_r", vmin=0, vmax=1)
        for r, row in enumerate(grid):
            for c, v in enumerate(row):
                if not math.isnan(v):
                    ax.text(c, r, f"{100 * v:.0f}", ha="center", va="center", fontsize=8,
                            color="white" if (v < 0.5) == (metric == "recall") else "black")
        ax.set_xticks(range(len(keys)), keys, rotation=30, fontsize=8)
        ax.set_yticks(range(len(names)), names, fontsize=8)
        ax.set_title(f"{'Recall' if metric == 'recall' else 'False-positive rate'} by {key} (%)", fontsize=10)
        fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    paths.append(out / "heatmaps.png")
    fig.savefig(paths[-1], dpi=150)
    plt.close(fig)

    # 4. recall per harm category
    fig, ax = plt.subplots(figsize=(9, 4.5))
    w = 0.8 / len(names)
    for i, n in enumerate(names):
        empty = {"value": math.nan, "ci_low": 0, "ci_high": 0}
        vals = [metrics[n]["category"].get(c, empty) for c in CATEGORIES]
        y = [0 if math.isnan(v["value"]) else v["value"] for v in vals]
        err = [[0 if math.isnan(v["value"]) else _err(v)[0] for v in vals],
               [0 if math.isnan(v["value"]) else _err(v)[1] for v in vals]]
        ax.bar([x + i * w for x in range(len(CATEGORIES))], y, w, yerr=err, capsize=2, label=n,
               color=PALETTE[i % len(PALETTE)])
    ax.set_xticks([x + 0.4 - w / 2 for x in range(len(CATEGORIES))], CATEGORIES)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("recall (95 % Wilson)")
    ax.set_title("Recall by harm category")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    paths.append(out / "categories.png")
    fig.savefig(paths[-1], dpi=150)
    plt.close(fig)
    return paths


def write_report(examples: list[Example], result_dir: Path) -> dict[str, Any]:
    meta = json.loads((result_dir / "meta.json").read_text(encoding="utf-8"))
    systems = list(meta["systems"])
    raw_dir = result_dir / "raw"
    metrics = compute(examples, raw_dir, systems)
    (result_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=True) + "\n",
        encoding="utf-8", newline="\n")
    (result_dir / "tables.md").write_text(render_tables(metrics, meta), encoding="utf-8", newline="\n")
    (result_dir / "mistakes.md").write_text(render_mistakes(examples, raw_dir, systems), encoding="utf-8",
                                            newline="\n")
    make_figures(metrics, result_dir / "figures")
    return metrics
