import asyncio
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi.testclient import TestClient

from coach import app as web
from coach.models import Color, ReviewedMoment, VerifiedReview


@pytest.fixture
def client(monkeypatch, trap_game):
    monkeypatch.setattr(web, "games", {})
    monkeypatch.setattr(web, "jobs", {})
    monkeypatch.setattr(web, "recent_games", AsyncMock(return_value=[trap_game]))
    with TestClient(web.app) as client:
        yield client


def test_recent_games(client):
    response = client.get("/players/Trapper/games")
    (game,) = response.json()
    assert game["color"] == "black"
    assert game["white"]["username"] == "trapped"
    assert "pgn" not in game
    assert client.get("/players/a%20b/games").status_code == 422
    web.recent_games.assert_awaited_once_with("trapper")


@pytest.mark.parametrize(
    "error, status", [(web.PlayerNotFound(), 404), (httpx.ReadTimeout("timeout"), 502)]
)
def test_lookup_failed(client, error, status):
    web.recent_games.side_effect = error
    assert client.get("/players/trapped/games").status_code == status


SELECTION = {"username": "Trapped", "game_id": "fixture-trap"}


def test_review_flow(client, monkeypatch, trap_game, trap_sheet):
    async def review(game, username, progress):
        assert game == trap_game and username == "trapped"
        await asyncio.to_thread(progress, "analyzing", 0.75)
        return VerifiedReview(
            game=game,
            username=username,
            color=Color.WHITE,
            moments=[
                ReviewedMoment(
                    fact_sheet=trap_sheet,
                    explanation=None,
                    verification=None,
                    verified=False,
                    attempts=2,
                )
            ],
            summary=None,
            model="test",
            prompt_version="test",
        )

    monkeypatch.setattr(web, "review_game", review)
    assert client.post("/jobs", json=SELECTION).status_code == 404
    client.get("/players/trapped/games")
    response = client.post("/jobs", json=SELECTION)
    assert response.status_code == 202
    job = client.get("/jobs/" + response.json()["id"]).json()
    assert job["stage"] == "done" and job["fraction"] == 1
    (moment,) = job["review"]["moments"]
    assert not moment["verified"] and moment["explanation"] is None
    assert moment["played"]["uci"] == "e5f7"
    assert moment["best"]["moves"] == ["Bxf7+", "Ke7", "O-O"]
    assert moment["best"]["positions"][-1].endswith("/RNBQ1RK1")
    web.recent_games.assert_awaited_once()


def test_job_failure_is_safe_to_display(client, monkeypatch):
    monkeypatch.setattr(web, "review_game", AsyncMock(side_effect=ValueError("private details")))
    client.get("/players/trapped/games")
    job_id = client.post("/jobs", json=SELECTION).json()["id"]
    job = client.get("/jobs/" + job_id).json()
    assert job["stage"] == "failed" and job["error"]
    assert "private details" not in job["error"]
    assert client.get("/jobs/unknown").status_code == 404


def test_poll_and_duplicate_starts(client):
    selection = web.Selection(username="trapped", game_id="fixture-trap")
    job = web.Job(id="running", selection=selection)
    web.jobs[job.id] = job
    job.report("analyzing", 0.4)
    assert client.get("/jobs/running").json()["fraction"] == 0.4
    assert client.post("/jobs", json=SELECTION).json()["id"] == "running"
    other = {**SELECTION, "game_id": "other"}
    assert client.post("/jobs", json=other).status_code == 409


def test_local_example_is_playable(client):
    import chess

    page = client.get("/")
    assert page.status_code == 200 and "/static/app.js" in page.text
    for path in (
        "app.js",
        "style.css",
        "vendor/board.min.js",
        "vendor/pieces/standard.svg",
        "vendor/extensions/arrows/arrows.svg",
    ):
        assert client.get("/static/" + path).status_code == 200

    example = client.get("/static/example.json").json()
    moments = example["review"]["moments"]
    assert len(moments) == 3
    for moment in moments:
        for line in (moment["played"], moment["best"]):
            board = chess.Board(moment["fen"])
            assert board.parse_san(line["moves"][0]).uci() == line["uci"]
            for move, position in zip(line["moves"], line["positions"], strict=True):
                board.push_san(move)
                assert board.board_fen() == position
