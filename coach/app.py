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
from pydantic import BaseModel, Field, StringConstraints

from coach.analyze import DEFAULT_SETTINGS, SearchLine, deepen, read_game, scan
from coach.example import EXAMPLES, example, shipped_tries
from coach.explain import CoachModel, explain_moment
from coach.fetch import PlayerNotFound, recent_games
from coach.models import EngineLine, Game, GameAnalysis, VerifiedReview
from coach.review import review_game
from coach.tries import TryError, build_try_sheet, try_response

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
    # kept for Tried moves; never sent to the browser
    game: Game | None = Field(default=None, exclude=True)
    analysis: GameAnalysis | None = Field(default=None, exclude=True)

    def report(self, stage: str, fraction: float) -> None:
        # Publish completion only once the review is ready to return.
        if stage != "done" and self.stage not in ("done", "failed"):
            self.stage, self.fraction = stage, fraction


# Replaced in tests.
make_coach = CoachModel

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
        # a Tried move is searched like the deep pass, so it's graded on the same scale
        "deep": {
            "depth": DEFAULT_SETTINGS.pass2_depth,
            "seconds": DEFAULT_SETTINGS.pass2_max_seconds,
        },
    }


async def run_job(job: Job, game: Game, analysis: GameAnalysis) -> None:
    try:
        result = await review_game(
            game, job.selection.username, progress=job.report, analysis=analysis
        )
        job.review = review_view(analysis, result)
    except Exception as exc:
        # A coaching/provider failure should never discard the completed game replay.
        logging.error("Coaching for %s failed (%s)", job.id, type(exc).__name__)
        job.review = review_view(analysis)
        job.review["notice"] = (
            "Coaching unavailable. Check the API settings. You can still review every move."
        )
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
    job = Job(id=uuid4().hex, selection=selection, game=game, analysis=analysis)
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


class TryRequest(BaseModel):
    moment: int = Field(ge=0)
    # deep search from the Key moment position, restricted to the tried move
    line: SearchLine


@app.post("/jobs/{job_id}/tries")
async def explain_try(job_id: str, request: TryRequest):
    """Explain a Tried move with the same Explain prompt and verifier as a Key moment."""
    name = job_id.removeprefix("example-")
    if job_id.startswith("example-") and name in EXAMPLES:
        game, analysis = example(name)
        shipped = shipped_tries(name).get(f"{request.moment}:{request.line.pv[0]}")
        if shipped:
            return shipped  # pre-explained, so the example works without an API key
    else:
        job = jobs.get(job_id)
        if not job or not job.analysis or not job.game:
            raise HTTPException(404, "Review expired. Choose the game again.")
        if job.stage != "done":
            raise HTTPException(409, "Wait for the review to finish.")
        game, analysis = job.game, job.analysis
    moments = analysis.key_moments
    if request.moment >= len(moments):
        raise HTTPException(404, "No such Key moment.")
    try:
        sheet = build_try_sheet(game, analysis.color, moments[request.moment], request.line)
    except TryError as exc:
        raise HTTPException(422, str(exc)) from None
    try:
        result = await explain_moment(make_coach(), sheet)
    except (anthropic.APIError, TypeError):
        # TypeError: the client was created without any credentials
        raise HTTPException(
            502, "Coaching unavailable for this move. Set ANTHROPIC_API_KEY to explain any move."
        ) from None
    return try_response(request.moment, sheet, result)
