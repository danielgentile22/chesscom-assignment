import pytest
from fastapi.testclient import TestClient

from coach import app as web
from coach.analyze import SearchLine
from coach.explain import CoachModel, render_fact_sheet
from coach.models import Classification, Color, GameAnalysis, MomentExplanation, Standing
from coach.tries import TryError, build_try_sheet, tried_moment

from .conftest import trap_moment
from .test_explain import FakeClient

# From the trap position (White to move), scores are relative to White, the Reviewed player.
D3 = SearchLine(score=-400, mate=False, pv=["d2d3", "d4f3", "e1f1", "g5g2"])
BEST = SearchLine(score=40, mate=False, pv=["c4f7", "e8e7", "e1g1"])


def test_tried_move_is_graded_against_the_deep_lines():
    tried = tried_moment(trap_moment(), D3)
    assert tried.played.move_san == "d3"
    assert tried.win_before == 55 and tried.win_after < 30
    assert tried.classification == Classification.BLUNDER
    assert tried_moment(trap_moment(), BEST).classification != Classification.BLUNDER


def test_an_engine_choice_keeps_its_deep_line():
    # a fresh restricted search scores Bxf7+ lower, but the moment's own deep line is used
    weaker = SearchLine(score=-300, mate=False, pv=["c4f7", "e8e7"])
    tried = tried_moment(trap_moment(), weaker)
    assert tried.played == trap_moment().best_lines[0]
    assert tried.classification == Classification.ONLY_MOVE


def test_game_move_and_illegal_lines_are_refused():
    with pytest.raises(TryError):
        tried_moment(trap_moment(), SearchLine(score=0, mate=False, pv=["e5f7"]))  # the game move
    with pytest.raises(TryError):
        tried_moment(trap_moment(), SearchLine(score=0, mate=False, pv=["a1a8"]))


def test_try_sheet_keeps_the_game_move_for_comparison(trap_game):
    sheet = build_try_sheet(trap_game, Color.WHITE, trap_moment(), D3)
    assert sheet.played_in_game.move_san == "Nxf7"
    assert ["Nxf7", "Qxg2", "Rf1", "Qxe4+"] in sheet.allowed_lines
    assert ["d3", "Nf3+", "Kf1", "Qxg2+"] in sheet.allowed_lines
    text = render_fact_sheet(sheet)
    assert "- Move tried: `d3`" in text and "it was NOT played in the game" in text
    assert "the move played in the game was `Nxf7` (blunder" in text
    assert "Engine choice 2 (the move played in the game)" in text
    assert "PIECES LEFT IN DANGER BY THE MOVE TRIED" in text


def _explanation(text, verdict=Classification.BLUNDER, standing=Standing.OPPONENT):
    return MomentExplanation(
        headline="d3 lets the queen in",
        what_happened=text,
        why_it_matters="",
        lesson="Watch the f3 square.",
        verdict=verdict,
        standing_after=standing,
    )


@pytest.fixture
def done_job(trap_game, tmp_path, monkeypatch):
    analysis = GameAnalysis(
        game_id=trap_game.id,
        username="trapped",
        color=Color.WHITE,
        settings_key="test",
        key_moments=[trap_moment()],
        replay=[],
        start_fen=trap_moment().fen_before,
        start_cp=0,
        start_mate=None,
    )
    job = web.Job(
        id="job1",
        selection=web.Selection(username="trapped", game_id=trap_game.id),
        stage="done",
        review={},
        game=trap_game,
        analysis=analysis,
    )
    monkeypatch.setitem(web.jobs, "job1", job)

    def install(outputs):
        client = FakeClient(outputs)
        monkeypatch.setattr(
            web, "make_coach", lambda: CoachModel(client=client, model="t", cache_dir=tmp_path)
        )
        return client

    return install


def _post(line):
    return TestClient(web.app).post(
        "/jobs/job1/tries", json={"moment": 0, "line": line.model_dump()}
    )


def test_endpoint_explains_and_verifies_a_tried_move(done_job):
    client = done_job([_explanation("After `d3` comes `Nf3+`; in the game `Nxf7` lost too.")])
    response = _post(D3)
    assert response.status_code == 200
    body = response.json()
    assert body["move"] == "d3" and body["classification"] == "blunder" and body["verified"]
    prompt = client.requests[0]["messages"][0]["content"]
    assert "it was NOT played in the game" in prompt


def test_endpoint_runs_the_same_verifier(done_job):
    done_job([_explanation("Better was `h3`."), _explanation("Better was `h3`.")])
    body = _post(D3).json()
    assert not body["verified"] and "`h3` is not in the fact sheet" in body["issues"][0]


def test_endpoint_refuses_the_game_move_and_unknown_jobs(done_job):
    done_job([])
    assert _post(SearchLine(score=0, mate=False, pv=["e5f7"])).status_code == 422
    missing = TestClient(web.app).post(
        "/jobs/nope/tries", json={"moment": 0, "line": D3.model_dump()}
    )
    assert missing.status_code == 404


def test_job_response_never_includes_the_stored_analysis(done_job):
    done_job([])
    body = TestClient(web.app).get("/jobs/job1").json()
    assert "analysis" not in body and "game" not in body
