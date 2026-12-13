import chess
import pytest

from coach.analyze import (
    SearchLine,
    Settings,
    _sacrifice,
    analyze_game,
    classify,
    select_key_moments,
    win_pct_from_cp,
)
from coach.models import Classification, Color, EngineLine, KeyMoment

from .conftest import needs_engine


def test_win_probability_is_symmetric_and_saturates():
    assert win_pct_from_cp(0) == pytest.approx(50)
    assert win_pct_from_cp(300) + win_pct_from_cp(-300) == pytest.approx(100)
    assert win_pct_from_cp(100_000) == pytest.approx(100)
    # +8 to +5 costs far less than +1 to -2
    assert win_pct_from_cp(800) - win_pct_from_cp(500) < 10
    assert win_pct_from_cp(100) - win_pct_from_cp(-200) > 20


def _classify(**kw):
    base = dict(
        win_loss=0.0, played_is_best=False, only_move_gap=None, win_before=50.0, legal_moves=20
    )
    return classify(**{**base, **kw})


@pytest.mark.parametrize(
    "loss,expected",
    [
        (35, Classification.BLUNDER),
        (30, Classification.BLUNDER),
        (25, Classification.MISTAKE),
        (12, Classification.INACCURACY),
        (9.9, Classification.GOOD),
    ],
)
def test_loss_thresholds(loss, expected):
    assert _classify(win_loss=loss) == expected


def test_only_move_rules():
    only = dict(played_is_best=True, only_move_gap=25.0)
    assert _classify(**only) == Classification.ONLY_MOVE
    assert _classify(**{**only, "only_move_gap": 15.0}) == Classification.BEST
    assert _classify(**{**only, "played_is_best": False}) == Classification.GOOD
    # decided positions and forced moves don't count
    assert _classify(**only, win_before=95.0) == Classification.BEST
    assert _classify(**only, legal_moves=1) == Classification.BEST


def _moment(ply, cls, loss=0.0, gap=None):
    line = EngineLine(
        move_san="e4", move_uci="e2e4", win_pct=50, score_cp=0, mate_in=None, pv_san=["e4"]
    )
    return KeyMoment(
        ply=ply,
        move_number=ply // 2 + 1,
        color=Color.WHITE,
        fen_before="",
        played=line,
        best_lines=[line],
        win_before=50,
        win_after=50 - loss,
        win_loss=loss,
        only_move_gap=gap,
        classification=cls,
        clock_seconds=None,
    )


def test_selection_keeps_best_only_move_and_orders_by_ply():
    moments = [
        _moment(10, Classification.BLUNDER, loss=45),
        _moment(20, Classification.MISTAKE, loss=25),
        _moment(30, Classification.BLUNDER, loss=40),
        _moment(40, Classification.ONLY_MOVE, gap=21),
        _moment(50, Classification.GOOD),
    ]
    chosen = select_key_moments(moments, 3)
    assert [m.ply for m in chosen] == [10, 30, 40]


def test_selection_never_invents_moments():
    assert select_key_moments([_moment(4, Classification.GOOD)], 3) == []
    assert len(select_key_moments([_moment(4, Classification.MISTAKE, loss=22)], 3)) == 1


@needs_engine
def test_trap_game_finds_whites_blunder(trap_game, tmp_path, monkeypatch):
    monkeypatch.setenv("COACH_CACHE_DIR", str(tmp_path))
    fast = Settings(pass1_depth=10, pass2_depth=12, opening_skip_moves=0)
    analysis = analyze_game(trap_game, "trapped", fast)
    assert analysis.color == Color.WHITE
    assert all(m.color == Color.WHITE for m in analysis.key_moments)
    assert any(m.classification == Classification.BLUNDER for m in analysis.key_moments)
    assert len(analysis.replay) == 14
    assert analysis.replay[-1].san == "Nf3#"
    assert analysis.replay[-1].mate == 0
    assert all(m.best and (m.cp is not None or m.mate is not None) for m in analysis.replay)
    assert list(tmp_path.rglob("*.json")), "analysis should be cached"


def test_positive_game_gets_teaching_positions():
    choices = []
    for i in range(8):
        m = _moment(i * 2, Classification.BEST, gap=i)
        m.best_lines.append(m.played.model_copy(update={"move_san": "d4"}))
        choices.append(m)
    selected = select_key_moments(choices)
    assert [m.ply for m in selected] == [6, 10, 14]
    assert all(m.classification == Classification.BEST for m in selected)


def test_sacrifice_needs_material_loss_and_a_sound_position():
    board = chess.Board("r2qr1k1/b4pp1/2p1b1np/1p1npN2/p2P4/2P1BN1P/PPBQ1PP1/R3R1K1 w - - 0 19")
    line = SearchLine(score=100, mate=False, pv=["f5g7", "g8g7", "e3h6"]).line(board)
    assert _sacrifice(board, line)
    assert not _sacrifice(board, line.model_copy(update={"win_pct": 12}))
    assert not _sacrifice(board, line.model_copy(update={"pv_san": ["Ng3", "Nxe3", "Rxe3"]}))


def test_browser_search_has_to_be_legal():
    with pytest.raises(ValueError):
        SearchLine(score=25, mate=False, pv=["e2e4", "e2e3"]).line(chess.Board())
    assert SearchLine(score=80, mate=False, pv=["e7e5"]).white_score(chess.BLACK) == (-80, None)
