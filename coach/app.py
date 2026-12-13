"""Local, single-worker web app for choosing and reviewing recent games."""

import asyncio
import logging
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import anthropic
import chess
import httpx
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from coach.fetch import PlayerNotFound, recent_games
from coach.models import EngineLine, Game, VerifiedReview
from coach.review import review_game

load_dotenv()
STATIC = Path(__file__).with_name("static")
app = FastAPI(title="Chess coach")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

Username = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{1,64}$")]


class Selection(BaseModel):
    username: Username
    game_id: str


class Job(BaseModel):
    id: str
    selection: Selection
    stage: str = "analyzing"
    fraction: float = 0
    review: dict | None = None
    error: str | None = None

    def report(self, stage: str, fraction: float) -> None:
        # Publish completion only once the review is ready to return.
        if stage != "done" and self.stage not in ("done", "failed"):
            self.stage, self.fraction = stage, fraction


# Keep recent selections and results bounded. The persistent caches belong to the pipeline.
games: dict[str, list[Game]] = {}
jobs: dict[str, Job] = {}


@app.get("/")
async def index():
    return FileResponse(STATIC / "index.html")


@app.get("/players/{username}/games")
async def list_games(username: Username):
    username = username.lower()
    try:
        recent = await recent_games(username)
    except PlayerNotFound:
        raise HTTPException(404, "No Chess.com player found. Check the username.") from None
    except httpx.HTTPError:
        raise HTTPException(502, "Couldn’t load games from Chess.com. Try again shortly.") from None
    games.pop(username, None)
    games[username] = recent
    if len(games) > 16:
        del games[next(iter(games))]
    return [
        {**game.model_dump(exclude={"pgn"}), "color": game.color_of(username)} for game in recent
    ]


def _line(fen: str, line: EngineLine) -> dict:
    """Let the page step through an engine line without a second chess rules library."""
    board = chess.Board(fen)
    positions = []
    for san in line.pv_san:
        board.push_san(san)
        positions.append(board.board_fen())
    return {"uci": line.move_uci, "moves": line.pv_san, "positions": positions}


def review_view(review: VerifiedReview) -> dict:
    moments = []
    for item in review.moments:
        m = item.fact_sheet.moment
        moments.append(
            {
                "number": m.move_number,
                "fen": m.fen_before,
                "played": _line(m.fen_before, m.played),
                "best": _line(m.fen_before, m.best_lines[0]),
                "classification": m.classification,
                "before": m.win_before,
                "after": m.win_after,
                "verified": item.verified,
                "issues": [i.detail for i in item.verification.issues] if item.verification else [],
                "explanation": item.explanation,
            }
        )
    return {"moments": moments, "summary": review.summary}


async def run_job(job: Job, game: Game) -> None:
    loop = asyncio.get_running_loop()

    # Stockfish reports from a worker thread. Keep all job mutations on the event loop.
    def progress(stage: str, fraction: float) -> None:
        loop.call_soon_threadsafe(job.report, stage, fraction)

    try:
        result = await review_game(game, job.selection.username, progress=progress)
        job.review = review_view(result)
        job.stage, job.fraction = "done", 1
        return
    except anthropic.AuthenticationError:
        job.error = "Check ANTHROPIC_API_KEY in .env and restart the app."
    except anthropic.AnthropicError:
        job.error = "The coach couldn’t respond. Check the API settings and try again."
    except (FileNotFoundError, RuntimeError) as exc:
        if isinstance(exc, FileNotFoundError) or "Stockfish not found" in str(exc):
            job.error = "Install Stockfish or set STOCKFISH_PATH in .env and restart the app."
        else:
            job.error = "Couldn’t finish this review. Try another game."
    except Exception as exc:
        # Provider error bodies may contain sensitive information.
        logging.error("Review %s failed (%s)", job.id, type(exc).__name__)
        job.error = "Couldn’t finish this review. Try another game."
    job.stage = "failed"


@app.post("/jobs", status_code=202)
async def start_job(selection: Selection, background: BackgroundTasks):
    selection.username = selection.username.lower()
    for job in jobs.values():
        if job.stage not in ("done", "failed"):
            if job.selection == selection:
                return {"id": job.id}
            raise HTTPException(409, "A review is running. Try again when it finishes.")

    recent = games.get(selection.username, [])
    game = next((g for g in recent if g.id == selection.game_id), None)
    if not game:
        raise HTTPException(404, "This game is no longer available. Reload recent games.")
    job = Job(id=uuid4().hex, selection=selection)
    jobs[job.id] = job
    if len(jobs) > 20:
        del jobs[next(iter(jobs))]
    background.add_task(run_job, job, game)
    return {"id": job.id}


@app.get("/jobs/{job_id}")
async def get_job(job_id: str) -> Job:
    if job_id not in jobs:
        raise HTTPException(404, "Review expired. Choose the game again.")
    return jobs[job_id]
