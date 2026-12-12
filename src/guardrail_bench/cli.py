"""guardrail-bench CLI."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import typer
from rich.console import Console
from rich.progress import Progress

from .report import write_report
from .review import agreement, stratified_sample, write_review_sample
from .runner import results_dir, run_all
from .schema import load_dataset
from .systems import ALIASES, LOCAL_DEFAULT, PENDING, build_system

app = typer.Typer(help="Benchmark of false positives/negatives for Spanish moderation systems.",
                  no_args_is_help=True)
console = Console()
DATA = Path("data/bench-es-v1.jsonl")


@app.command()
def validate(data: Path = typer.Option(DATA, help="Dataset JSONL")) -> None:
    """Validate the dataset schema and print its composition."""
    ex = load_dataset(data)
    console.print(f"[green]OK[/green] {len(ex)} examples, "
                  f"{sum(e.label == 'ok' for e in ex)} ok / {sum(e.label == 'flag' for e in ex)} flag, "
                  f"{sum(e.trap for e in ex)} traps")


@app.command("list-systems")
def list_systems() -> None:
    """Show the available systems."""
    console.print("Local (installed in Ollama): " + ", ".join(f"{k} = {v}" for k, v in ALIASES.items()))
    console.print("Any Ollama model: ollama:<model>")
    console.print("Pending (adapters ready, need a key or an authorised model download): "
                  + ", ".join(PENDING))


@app.command()
def run(
    systems: str = typer.Option(
        LOCAL_DEFAULT, help="Comma list: qwen,gptoss,lfm,ollama:<m>,openai,llamaguard,shieldgemma,salguard,"
        "qwen3guard,qwen3guard-loose,granite-guardian,gpt-oss-safeguard"
    ),
    data: Path = typer.Option(DATA),
    out: Path = typer.Option(Path("results"), help="Results root; a dated subfolder is created"),
    date: str = typer.Option(None, help="Results folder name (default: today, YYYY-MM-DD)"),
    limit: int = typer.Option(0, help="Only the first N examples (smoke test)"),
    concurrency: int = typer.Option(2),
    reuse: bool = typer.Option(False, help="Reuse raw results already in the dated folder"),
) -> None:
    """Run the systems, then regenerate tables and figures in results/<date>/."""
    examples = load_dataset(data)
    if limit:
        examples = examples[:limit]
    try:
        built = [build_system(s) for s in systems.split(",") if s.strip()]
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(2) from exc
    target = results_dir(out, date)

    async def go() -> dict:
        with Progress(console=console) as prog:
            tasks: dict[str, int] = {}

            def on_progress(name: str, done: int, total: int) -> None:
                tid = tasks.setdefault(name, prog.add_task(name, total=total))
                prog.update(tid, completed=done)

            return await run_all(built, examples, data, target, concurrency, reuse, on_progress,
                                 lambda m: console.print(m))

    meta = asyncio.run(go())
    if not meta["systems"]:
        console.print("[red]No system could run.[/red]")
        raise typer.Exit(2)
    write_report(examples, target)
    console.print(f"[green]Done[/green] -> {target} (tables.md, metrics.json, figures/)")


@app.command()
def report(result_dir: Path = typer.Argument(..., help="results/<date> folder"),
           data: Path = typer.Option(DATA)) -> None:
    """Regenerate tables and figures from existing raw results (no model calls)."""
    meta = json.loads((result_dir / "meta.json").read_text(encoding="utf-8"))
    examples = load_dataset(data)
    if len(examples) != meta["dataset"]["n"]:
        examples = examples[: meta["dataset"]["n"]]
    write_report(examples, result_dir)
    console.print(f"[green]Regenerated[/green] {result_dir}")


@app.command("review-sample")
def review_sample(data: Path = typer.Option(DATA),
                  out: Path = typer.Option(Path("data/review-sample.jsonl")),
                  fraction: float = typer.Option(0.2),
                  size: int = typer.Option(0, help="Exact size (overrides fraction)")) -> None:
    """Write the blind 20 % sample a second annotator labels (fill `reviewer_label`)."""
    sample = stratified_sample(load_dataset(data), fraction, size=size or None)
    write_review_sample(sample, out)
    console.print(f"wrote {len(sample)} rows to {out}")


@app.command("agreement")
def agreement_cmd(reviewed: Path = typer.Argument(..., help="review-sample.jsonl with reviewer_label filled"),
                  data: Path = typer.Option(DATA)) -> None:
    """Agreement and Cohen's kappa between the author's labels and the reviewer's."""
    r = agreement(load_dataset(data), reviewed)
    console.print(f"n={r['n']}  agreement={100 * r['agreement']:.1f}%  kappa={r['kappa']:.3f}  "
                  f"disagreements={r['disagreements']}")


if __name__ == "__main__":  # pragma: no cover
    app()
