import chess

from coach.facts import line_facts, material, outcome, pieces_in_danger
from coach.models import Color, EngineLine


def test_material_counts_from_each_side():
    board = chess.Board("4k3/8/8/8/8/8/8/R3K3 w - - 0 1")
    assert material(board, chess.WHITE) == 5
    assert material(board, chess.BLACK) == -5


def test_pieces_in_danger():
    # white knight on e5 attacked by the d6 pawn (cheaper) though defended; rook a1 is safe
    board = chess.Board("4k3/8/3p4/4N3/3P4/8/8/R3K3 w - - 0 1")
    notes = pieces_in_danger(board, chess.WHITE)
    assert [(n.piece, n.square) for n in notes] == [("knight", "e5")]
    assert notes[0].attackers == ["pawn on d6"]


def test_every_move_of_a_line_gets_facts():
    # Rh8 attacks Black's loose a8 rook, then Black's reply Rxh8 takes White's rook
    board = chess.Board("r7/4k3/8/8/8/8/8/4K2R w - - 0 1")
    line = EngineLine(
        move_san="Rh8",
        move_uci="h1h8",
        win_pct=10,
        score_cp=-500,
        mate_in=None,
        pv_san=["Rh8", "Rxh8"],
    )
    first, reply = line_facts(board, line, chess.WHITE).moves
    assert first.by_reviewed_player and not first.is_check and first.captured is None
    assert first.threatens == ["Black's rook on a8"]
    assert not reply.by_reviewed_player
    assert reply.captured == "White's rook on h8"


def test_threats_deep_inside_a_line_are_found():
    # the third move of the line, Nc7+, forks Black's king and the rook on a8
    board = chess.Board("r3k3/8/8/8/8/8/8/1N2K3 w - - 0 1")
    line = EngineLine(
        move_san="Nc3",
        move_uci="b1c3",
        win_pct=90,
        score_cp=500,
        mate_in=None,
        pv_san=["Nc3", "Kd8", "Nb5", "Ke8", "Nc7+"],
    )
    last = line_facts(board, line, chess.WHITE).moves[-1]
    assert last.is_check and last.threatens == ["Black's rook on a8"]


def test_mate_detected():
    board = chess.Board("6k1/5ppp/8/8/8/8/8/3QK3 w - - 0 1")
    line = EngineLine(
        move_san="Qd8#",
        move_uci="d1d8",
        win_pct=100,
        score_cp=None,
        mate_in=1,
        pv_san=["Qd8#"],
    )
    assert line_facts(board, line, chess.WHITE).moves[0].is_mate


def test_fact_sheet_keeps_each_line_separately(trap_sheet):
    sheet = trap_sheet
    assert sheet.reviewed_player == "trapped" and sheet.opponent == "trapper"
    assert sheet.reviewed_player_outcome == "lost"
    assert sheet.allowed_lines == [["Nxf7", "Qxg2", "Rf1", "Qxe4+"], ["Bxf7+", "Ke7", "O-O"]]
    assert set(sheet.allowed_moves) == {"Nxf7", "Qxg2", "Rf1", "Qxe4+", "Bxf7+", "Ke7", "O-O"}
    played, reply = sheet.played_facts.moves[:2]
    assert played.captured == "Black's pawn on f7"
    assert reply.captured == "White's pawn on g2"


def test_outcome(trap_game):
    assert outcome(trap_game, Color.WHITE) == "lost"
    assert outcome(trap_game, Color.BLACK) == "won"


def test_a_line_that_stops_mid_exchange_is_marked():
    line = EngineLine(
        move_san="e4",
        move_uci="e2e4",
        win_pct=50,
        score_cp=30,
        mate_in=None,
        pv_san=["e4", "d5", "exd5"],
    )
    facts = line_facts(chess.Board(), line, chess.WHITE)
    assert facts.material_end == 1
    assert facts.open_capture == "Black can recapture on d5"
