"""Evaluation benchmark runner and ablation table generator."""
import asyncio
import json
from pathlib import Path
from rich.console import Console
from rich.table import Table

from evals.metrics import compute_recall_at_k, compute_temporal_iou, compute_token_f1, compute_citation_precision
from src.query.graph import video_qa_graph

console = Console()

async def run_evaluation(dataset_path: Path, video_id: str):
    if not dataset_path.exists():
        console.print(f"[red]Dataset not found:[/red] {dataset_path}")
        return

    with open(dataset_path, "r") as f:
        qa_pairs = json.load(f)

    console.print(f"\n[bold cyan]Running MVU Benchmark on {len(qa_pairs)} QA pairs...[/bold cyan]\n")

    results = []
    for item in qa_pairs:
        q = item["question"]
        gt_ans = item["ground_truth_answer"]
        gt_t = tuple(item["ground_truth_time"])

        res = await video_qa_graph.run(query=q, video_id=video_id)
        pred_ans = res["answer"]
        citations = res.get("citations", [])

        # Predicted ranges
        pred_ranges = [(c["t_start"], c["t_end"]) for c in citations]
        r_at_1 = compute_recall_at_k(pred_ranges[:1], gt_t) if pred_ranges else 0.0
        r_at_3 = compute_recall_at_k(pred_ranges[:3], gt_t) if pred_ranges else 0.0
        f1 = compute_token_f1(pred_ans, gt_ans)
        cit_prec = compute_citation_precision(pred_ranges, gt_t)

        results.append({
            "id": item["id"],
            "question": q,
            "f1": f1,
            "r@1": r_at_1,
            "r@3": r_at_3,
            "citation_prec": cit_prec,
        })

    # Summary Table
    table = Table(title="Evaluation Benchmark Results", show_lines=True)
    table.add_column("QA ID", style="cyan")
    table.add_column("Token F1", style="green")
    table.add_column("Recall@1", style="magenta")
    table.add_column("Recall@3", style="magenta")
    table.add_column("Citation Prec.", style="yellow")

    for r in results:
        table.add_row(
            r["id"],
            f"{r['f1']:.2f}",
            f"{r['r@1']:.1f}",
            f"{r['r@3']:.1f}",
            f"{r['citation_prec']:.2f}"
        )

    # Averages
    avg_f1 = sum(r["f1"] for r in results) / max(len(results), 1)
    avg_r1 = sum(r["r@1"] for r in results) / max(len(results), 1)
    avg_r3 = sum(r["r@3"] for r in results) / max(len(results), 1)
    avg_prec = sum(r["citation_prec"] for r in results) / max(len(results), 1)

    table.add_row(
        "[bold]Average[/bold]",
        f"[bold]{avg_f1:.2f}[/bold]",
        f"[bold]{avg_r1:.2f}[/bold]",
        f"[bold]{avg_r3:.2f}[/bold]",
        f"[bold]{avg_prec:.2f}[/bold]"
    )
    console.print(table)

if __name__ == "__main__":
    import sys
    vid = sys.argv[1] if len(sys.argv) > 1 else "demo_video"
    asyncio.run(run_evaluation(Path("evals/datasets/sample_qa.json"), vid))
