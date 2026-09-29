"""Command Line Interface (CLI) for Multimodal Video Understanding."""
import asyncio
from pathlib import Path
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from src.utils.logger import logger
from src.utils.storage import storage_manager
from src.db.session import init_db, AsyncSessionLocal
from src.db.repository import VideoRepository
from src.workers.pipeline import process_video_pipeline
from src.query.graph import video_qa_graph
from src.query.retriever import hybrid_retriever
from src.clips.clipper import video_clipper

app = typer.Typer(
    name="mvu",
    help="Multimodal Video Understanding CLI - Ingestion, Search, QA, and Clips"
)
console = Console()

@app.command()
def ingest(
    video_path: str = typer.Argument(..., help="Path to video file (.mp4, .mov, etc.)"),
    title: str = typer.Option(None, "--title", "-t", help="Custom video title"),
):
    """Ingests a video file and processes the multimodal perception pipeline."""
    p = Path(video_path).resolve()
    if not p.exists():
        console.print(f"[red]Error:[/red] File not found: {p}")
        raise typer.Exit(1)

    async def _run():
        await init_db()
        async with AsyncSessionLocal() as session:
            repo = VideoRepository(session)
            v_title = title or p.stem
            console.print(f"[bold cyan]Ingesting video:[/bold cyan] {p.name}")
            video = await repo.create_video(
                title=v_title,
                filename=p.name,
                filepath=str(p),
                file_size_bytes=p.stat().st_size,
            )
            console.print(f"[green]Created Video ID:[/green] [bold yellow]{video.id}[/bold yellow]")
            console.print("[dim]Running multimodal perception pipeline...[/dim]")

            await process_video_pipeline(video.id, session)

            # Refresh video record
            v = await repo.get_video(video.id)
            if v and v.status == "ready":
                console.print(Panel(
                    f"[bold green]Video Successfully Processed![/bold green]\n\n"
                    f"Title: {v.title}\n"
                    f"Duration: {v.duration:.1f}s | FPS: {v.fps}\n"
                    f"Moments: {len(v.moments)} | Chapters: {len(v.chapters)}\n\n"
                    f"[bold]Summary:[/bold]\n{v.summary_short}",
                    title="Processing Result"
                ))
            else:
                console.print(f"[bold red]Processing failed or incomplete:[/bold red] {v.error_message if v else 'Unknown'}")

    asyncio.run(_run())

@app.command()
def ask(
    video_id: str = typer.Argument(..., help="Video ID to query"),
    question: str = typer.Argument(..., help="Question in natural language"),
):
    """Asks questions about video content and returns answers with citations."""
    async def _run():
        await init_db()
        console.print(f"[cyan]Querying Video:[/cyan] {video_id}")
        console.print(f"[bold]Question:[/bold] {question}\n")

        res = await video_qa_graph.run(query=question, video_id=video_id)

        console.print(Panel(
            f"[bold white]{res['answer']}[/bold white]\n\n"
            f"[dim]Confidence: {res['confidence'] * 100:.0f}% | Intent: {res['intent']}[/dim]",
            title="Answer",
            border_style="green"
        ))

        citations = res.get("citations", [])
        if citations:
            table = Table(title="Evidence Citations", show_lines=True)
            table.add_column("Timestamp", style="cyan", width=15)
            table.add_column("Type", style="magenta", width=12)
            table.add_column("Evidence Content", style="white")

            for c in citations:
                t_str = c.get("timestamp_str", f"{c.get('t_start'):.1f}s")
                c_type = c.get("type", "moment")
                content = []
                if c.get("transcript"):
                    content.append(f"Speech: \"{c['transcript']}\"")
                if c.get("ocr"):
                    content.append(f"Slide: {', '.join(c['ocr'])}")
                if c.get("caption"):
                    content.append(f"Visual: {c['caption']}")
                table.add_row(t_str, c_type, "\n".join(content) or "Scene match")

            console.print(table)

    asyncio.run(_run())

@app.command()
def search(
    query: str = typer.Argument(..., help="Search query"),
    video_id: str = typer.Option(None, "--video-id", "-v", help="Filter by video ID"),
    top_k: int = typer.Option(5, "--top-k", "-k", help="Number of results"),
):
    """Performs hybrid semantic search across video moments."""
    async def _run():
        await init_db()
        from src.indexing.keyword_index import keyword_index
        from sqlalchemy import select
        from src.db.models import Moment
        async with AsyncSessionLocal() as session:
            stmt = select(Moment)
            if video_id:
                stmt = stmt.where(Moment.video_id == video_id)
            res = await session.execute(stmt)
            moments = list(res.scalars().all())
            if moments:
                m_dicts = [{
                    "id": m.id,
                    "video_id": m.video_id,
                    "t_start": m.t_start,
                    "t_end": m.t_end,
                    "transcript": m.transcript,
                    "caption": m.caption,
                    "ocr_text": m.ocr_text or [],
                    "objects": m.objects or [],
                    "keyframes": m.keyframes or [],
                    "primary_thumbnail": m.primary_thumbnail,
                } for m in moments]
                keyword_index.build_index(m_dicts)

        console.print(f"[bold cyan]Searching moments for:[/bold cyan] '{query}'")
        results = hybrid_retriever.retrieve(query=query, video_id=video_id, top_k=top_k)

        if not results:
            console.print("[yellow]No matching moments found.[/yellow]")
            return

        table = Table(title=f"Top {len(results)} Search Hits", show_lines=True)
        table.add_column("Moment ID", style="dim", width=18)
        table.add_column("Timestamp", style="cyan", width=12)
        table.add_column("Score", style="green", width=8)
        table.add_column("Modalities", style="magenta", width=20)
        table.add_column("Snippet", style="white")

        for r in results:
            payload = r.get("payload", {})
            t0, t1 = r.get("t_start", 0.0), r.get("t_end", 0.0)
            snippet = payload.get("transcript") or payload.get("caption") or ", ".join(payload.get("ocr_text", []))
            table.add_row(
                r.get("moment_id", ""),
                f"{t0:.1f}s - {t1:.1f}s",
                f"{r.get('score', 0):.3f}",
                ", ".join(r.get("modalities", [])),
                snippet[:120] + "..." if len(snippet) > 120 else snippet
            )
        console.print(table)

    asyncio.run(_run())

@app.command()
def clip(
    video_id: str = typer.Argument(..., help="Video ID"),
    start: float = typer.Option(..., "--start", "-s", help="Start time in seconds"),
    end: float = typer.Option(..., "--end", "-e", help="End time in seconds"),
):
    """Extracts a video subclip for a specific time range."""
    async def _run():
        await init_db()
        async with AsyncSessionLocal() as session:
            repo = VideoRepository(session)
            v = await repo.get_video(video_id)
            if not v or not Path(v.filepath).exists():
                console.print(f"[red]Error:[/red] Video {video_id} not found.")
                raise typer.Exit(1)

            out_clip = video_clipper.create_custom_clip(Path(v.filepath), video_id, start, end)
            console.print(f"[bold green]Clip exported successfully:[/bold green] {out_clip}")

    asyncio.run(_run())

@app.command()
def serve(
    host: str = typer.Option("0.0.0.0", "--host", "-h", help="Bind host"),
    port: int = typer.Option(8000, "--port", "-p", help="Bind port"),
    reload: bool = typer.Option(False, "--reload", "-r", help="Auto reload"),
):
    """Starts the FastAPI backend server."""
    import uvicorn
    console.print(f"[bold green]Starting MVU API Server on {host}:{port}...[/bold green]")
    uvicorn.run("src.api.main:app", host=host, port=port, reload=reload)

if __name__ == "__main__":
    app()
