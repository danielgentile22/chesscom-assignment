import json

import pytest
from fastapi.testclient import TestClient

from coach import app as web
from coach.example import EXAMPLES, example, page, shipped_tries
from coach.tries import search_for

names = pytest.mark.parametrize("name", list(EXAMPLES))


@names
def test_example_rebuilds_the_same_moments_as_the_page_shows(name):
    _game, analysis = example(name)
    shown = json.loads(page(name).read_text())["review"]
    assert [m.ply for m in analysis.key_moments] == [m["ply"] for m in shown["moments"]]
    assert all(m["verified"] for m in shown["moments"])
    assert shown["deep"]["depth"] == 18


@names
def test_every_engine_alternative_is_pre_explained_and_verified(name):
    _game, analysis = example(name)
    tries = shipped_tries(name)
    for i, m in enumerate(analysis.key_moments):
        for line in m.best_lines:
            if line.move_uci != m.played.move_uci:
                assert tries[f"{i}:{line.move_uci}"]["verified"]


@names
def test_shipped_try_needs_no_model(monkeypatch, name):
    def no_model():
        raise AssertionError("a shipped answer must not call the model")

    monkeypatch.setattr(web, "make_coach", no_model)
    _game, analysis = example(name)
    moment = analysis.key_moments[0]
    alternative = next(
        line for line in moment.best_lines if line.move_uci != moment.played.move_uci
    )
    line = search_for(moment, alternative.move_uci)
    response = TestClient(web.app).post(
        f"/jobs/example-{name}/tries", json={"moment": 0, "line": line.model_dump()}
    )
    assert response.status_code == 200
    assert response.json()["move"] == alternative.move_san


def test_example_name_needs_its_prefix():
    response = TestClient(web.app).post(
        "/jobs/opera/tries", json={"moment": 0, "line": {"score": 0, "mate": False, "pv": ["e2e4"]}}
    )
    assert response.status_code == 404


def test_opera_game_ends_in_mate_with_morphy_reviewed():
    game, analysis = example("opera")
    assert analysis.color == "white" and game.result == "1-0"
    assert analysis.replay[-1].san == "Rd8#"
