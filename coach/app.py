"""Local, single-worker web app for choosing and reviewing recent games."""

import logging
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import anthropic
import httpx
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from coach.analyze import DEFAULT_SETTINGS, SearchLine, deepen, read_game, scan
from coach.fetch import PlayerNotFound, recent_games
from coach.models import EngineLine, Game, GameAnalysis, VerifiedReview
from coach.review import review_game

load_dotenv()
STATIC = Path(__file__).with_name("static")
app = FastAPI(title="Chess coach")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

Username = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{1,64}$")]


class Selection(BaseModel):
    username: Username
    game_id: str


class FirstPass(Selection):
    searches: list[list[SearchLine]]

    def analyze(self, game: Game) -> GameAnalysis:
        try:
            return scan(game, self.username, self.searches)
        except ValueError:
            raise HTTPException(422, "Invalid engine scan. Restart the review.") from None


class CompletedSearch(FirstPass):
    deep: list[list[SearchLine]]


class Job(BaseModel):
    id: str
    selection: Selection
    stage: str = "explaining"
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


def selected_game(selection: Selection) -> Game:
    recent = games.get(selection.username.lower(), [])
    game = next((g for g in recent if g.id == selection.game_id), None)
    if not game:
        raise HTTPException(404, "This game is no longer available. Reload recent games.")
    return game


@app.post("/positions")
async def game_positions(selection: Selection):
    pgn = read_game(selected_game(selection))
    return {
        "fen": pgn.board().fen(),
        "moves": [m.uci() for m in pgn.mainline_moves()],
        "terminal": pgn.end().board().is_game_over(),
        "settings": DEFAULT_SETTINGS,
        "version": DEFAULT_SETTINGS.key(),
    }


@app.post("/candidates")
async def candidates(first: FirstPass):
    analysis = first.analyze(selected_game(first))
    return [m.ply for m in analysis.key_moments]


def _line(line: EngineLine) -> dict:
    return {"uci": line.move_uci, "moves": line.pv_san}


def review_view(analysis: GameAnalysis, review: VerifiedReview | None = None) -> dict:
    moments = []
    for i, m in enumerate(analysis.key_moments):
        item = review.moments[i] if review else None
        verification = item.verification if item else None
        moments.append(
            {
                "ply": m.ply,
                "number": m.move_number,
                "fen": m.fen_before,
                "played": _line(m.played),
                "best": _line(m.best_lines[0]),
                "classification": m.classification,
                "before": m.win_before,
                "after": m.win_after,
                "verified": item.verified if item else False,
                "issues": [issue.detail for issue in verification.issues] if verification else [],
                "explanation": item.explanation if item else None,
            }
        )
    return {
        "start": {"fen": analysis.start_fen, "cp": analysis.start_cp, "mate": analysis.start_mate},
        "moves": analysis.replay,
        "moments": moments,
        "summary": review.summary if review else None,
    }


async def run_job(job: Job, game: Game, analysis: GameAnalysis) -> None:
    try:
        result = await review_game(
            game, job.selection.username, progress=job.report, analysis=analysis
        )
        job.review = review_view(analysis, result)
    except anthropic.AnthropicError:
        job.review = review_view(analysis)
        job.review["notice"] = (
            "Coaching unavailable. Check the Anthropic API settings. Engine analysis is ready."
        )
    except Exception as exc:
        logging.error("Review %s failed (%s)", job.id, type(exc).__name__)
        job.error = "Couldn’t finish this review. Try another game."
        job.stage = "failed"
        return
    job.stage, job.fraction = "done", 1


@app.post("/jobs", status_code=202)
async def start_job(search: CompletedSearch, background: BackgroundTasks):
    selection = Selection(username=search.username.lower(), game_id=search.game_id)
    for job in jobs.values():
        if job.stage not in ("done", "failed"):
            if job.selection == selection:
                return {"id": job.id}
            raise HTTPException(409, "A review is running. Try again when it finishes.")

    game = selected_game(selection)
    try:
        analysis = deepen(search.analyze(game), search.deep)
    except ValueError:
        raise HTTPException(422, "Invalid engine continuation. Restart the review.") from None
    job = Job(id=uuid4().hex, selection=selection)
    jobs[job.id] = job
    if len(jobs) > 20:
        del jobs[next(iter(jobs))]
    background.add_task(run_job, job, game, analysis)
    return {"id": job.id}


@app.get("/jobs/{job_id}")
async def get_job(job_id: str) -> Job:
    if job_id not in jobs:
        raise HTTPException(404, "Review expired. Choose the game again.")
    return jobs[job_id]
