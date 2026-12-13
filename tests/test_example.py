import json

from fastapi.testclient import TestClient

from coach import app as web
from coach.example import STATIC, example, shipped_tries
from coach.tries import search_for


def test_example_rebuilds_the_same_moments_as_the_page_shows():
    _game, analysis = example()
    page = json.loads(STATIC.read_text())["review"]
    assert [m.ply for m in analysis.key_moments] == [m["ply"] for m in page["moments"]]
    assert all(m["verified"] for m in page["moments"])
    assert page["deep"]["depth"] == 18


def test_every_engine_alternative_is_pre_explained_and_verified():
    _game, analysis = example()
    tries = shipped_tries()
    for i, m in enumerate(analysis.key_moments):
        for line in m.best_lines:
            if line.move_uci != m.played.move_uci:
                assert tries[f"{i}:{line.move_uci}"]["verified"]


def test_shipped_try_needs_no_model(monkeypatch):
    def no_model():
        raise AssertionError("a shipped answer must not call the model")

    monkeypatch.setattr(web, "make_coach", no_model)
    _game, analysis = example()
    moment = analysis.key_moments[0]
    line = search_for(moment, moment.best_lines[0].move_uci)
    response = TestClient(web.app).post(
        "/jobs/example/tries", json={"moment": 0, "line": line.model_dump()}
    )
    assert response.status_code == 200
    assert response.json()["move"] == moment.best_lines[0].move_san
