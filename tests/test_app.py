from unittest.mock import AsyncMock

import chess
import httpx
import pytest
from fastapi.testclient import TestClient

from coach import app as web
from coach.analyze import read_game
from coach.facts import build_fact_sheets
from coach.models import ReviewedMoment, VerifiedReview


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


@pytest.fixture
def completed(trap_game):
    game = read_game(trap_game)
    board = game.board()
    scans = []
    for played in game.mainline_moves():
        alternative = next((m for m in board.legal_moves if m != played), None)
        scans.append(
            [{"score": 10, "mate": False, "pv": [m.uci()]} for m in (played, alternative) if m]
        )
        board.push(played)
    scans.append([])
    first = web.FirstPass(**SELECTION, searches=scans)
    deep = [scans[m.ply] for m in first.analyze(trap_game).key_moments]
    return {**SELECTION, "searches": scans, "deep": deep}


def test_review_flow(client, monkeypatch, trap_game, completed):
    async def review(game, username, progress, analysis):
        assert game == trap_game and username == "trapped"
        progress("summarizing", 0)
        return VerifiedReview(
            game=game,
            username=username,
            color=analysis.color,
            analysis=analysis,
            moments=[
                ReviewedMoment(
                    fact_sheet=sheet,
                    explanation=None,
                    verification=None,
                    verified=False,
                    attempts=2,
                )
                for sheet in build_fact_sheets(game, analysis)
            ],
            summary=None,
            model="test",
            prompt_version="test",
        )

    monkeypatch.setattr(web, "review_game", review)
    assert client.post("/jobs", json=completed).status_code == 404
    client.get("/players/trapped/games")
    setup = client.post("/positions", json=SELECTION).json()
    assert setup["terminal"] and len(setup["moves"]) == 14
    chosen = client.post("/candidates", json=completed).json()
    response = client.post("/jobs", json=completed)
    assert response.status_code == 202
    job = client.get("/jobs/" + response.json()["id"]).json()
    assert job["stage"] == "done" and job["fraction"] == 1
    assert [m["ply"] for m in job["review"]["moments"]] == chosen
    assert [m["uci"] for m in job["review"]["moves"]] == setup["moves"]
    assert job["review"]["moves"][-1]["mate"] == 0
    web.recent_games.assert_awaited_once()


def test_invalid_browser_result_is_rejected(client, completed):
    client.get("/players/trapped/games")
    completed["searches"][0][0]["pv"] = ["e2e6"]
    assert client.post("/jobs", json=completed).status_code == 422


def test_coaching_failure_preserves_replay(client, monkeypatch, completed):
    monkeypatch.setattr(web, "review_game", AsyncMock(side_effect=ValueError("private details")))
    client.get("/players/trapped/games")
    job_id = client.post("/jobs", json=completed).json()["id"]
    job = client.get("/jobs/" + job_id).json()
    assert job["stage"] == "done"
    assert job["review"]["notice"] and len(job["review"]["moves"]) == 14
    assert "private details" not in str(job)
    assert client.get("/jobs/unknown").status_code == 404


def test_poll_and_duplicate_starts(client, completed):
    selection = web.Selection(username="trapped", game_id="fixture-trap")
    job = web.Job(id="running", selection=selection)
    web.jobs[job.id] = job
    job.report("analyzing", 0.4)
    assert client.get("/jobs/running").json()["fraction"] == 0.4
    assert client.post("/jobs", json=completed).json()["id"] == "running"
    other = {**completed, "game_id": "other"}
    assert client.post("/jobs", json=other).status_code == 409


def test_local_example_is_playable(client):
    page = client.get("/")
    assert page.status_code == 200 and "/static/app.js" in page.text
    for path in (
        "app.js",
        "style.css",
        "replay.js",
        "engine.js",
        "vendor/chess.min.js",
        "vendor/stockfish/stockfish-19-lite-single.js",
        "vendor/stockfish/stockfish-19-lite-single.wasm",
        "vendor/board.min.js",
        "vendor/pieces/standard.svg",
        "vendor/extensions/arrows/arrows.svg",
    ):
        assert client.get("/static/" + path).status_code == 200

    for name, plies in (("blitz", 62), ("opera", 33)):
        example_is_playable(client.get(f"/static/examples/{name}.json").json(), plies)


def example_is_playable(example, plies):
    moments = example["review"]["moments"]
    assert len(moments) == 3
    for moment in moments:
        for line in (moment["played"], moment["best"]):
            board = chess.Board(moment["fen"])
            assert board.parse_san(line["moves"][0]).uci() == line["uci"]
            for move in line["moves"]:
                board.push_san(move)
    board = chess.Board(example["review"]["start"]["fen"])
    for move in example["review"]["moves"]:
        assert board.parse_san(move["san"]).uci() == move["uci"]
        board.push_san(move["san"])
        assert board.fen() == move["fen"]
    assert len(example["review"]["moves"]) == plies


def test_replay_survives_zero_key_moments(trap_game, completed):
    first = web.FirstPass.model_validate(completed)
    analysis = first.analyze(trap_game)
    analysis.key_moments = []
    view = web.review_view(analysis)
    assert view["moments"] == []
    assert len(view["moves"]) == 14
    assert view["moves"][-1].san == "Nf3#"


def test_deep_pass_cannot_replace_game_moves(trap_game, completed):
    search = web.CompletedSearch.model_validate(completed)
    analysis = search.analyze(trap_game)
    original = [(m.san, m.fen, m.cp) for m in analysis.replay]
    assert analysis.key_moments
    search.deep[0].reverse()
    result = web.deepen(analysis, search.deep)
    assert [(m.san, m.fen, m.cp) for m in result.replay] == original
    with pytest.raises(ValueError):
        web.deepen(analysis, search.deep + [search.deep[0]])
