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


def test_line_facts_threat_and_reply():
    # Rh8 attacks the loose a8 rook, but the reply Rxh8 takes the rook
    board = chess.Board("r7/4k3/8/8/8/8/8/4K2R w - - 0 1")
    line = EngineLine(
        move_san="Rh8",
        move_uci="h1h8",
        win_pct=10,
        score_cp=-500,
        mate_in=None,
        pv_san=["Rh8", "Rxh8"],
    )
    facts = line_facts(board, line)
    assert not facts.is_check and not facts.is_capture and not facts.is_mate
    assert facts.threatens == ["rook on a8"]
    assert facts.reply_san == "Rxh8"
    assert facts.reply_is_capture and facts.reply_captured == "rook"


def test_mate_and_capture_detected():
    board = chess.Board("6k1/5ppp/8/8/8/8/8/3QK3 w - - 0 1")
    line = EngineLine(
        move_san="Qd8#", move_uci="d1d8", win_pct=100, score_cp=None, mate_in=1, pv_san=["Qd8#"]
    )
    assert line_facts(board, line).is_mate


def test_fact_sheet_lists_every_move_it_mentions(trap_sheet):
    sheet = trap_sheet
    assert sheet.reviewed_player == "trapped" and sheet.opponent == "trapper"
    assert sheet.reviewed_player_outcome == "lost"
    assert set(sheet.allowed_moves) == {"Nxf7", "Qxg2", "Rf1", "Qxe4+", "Bxf7+", "Ke7", "O-O"}
    assert sheet.played_facts.is_capture and sheet.played_facts.captured == "pawn"
    assert sheet.played_facts.reply_san == "Qxg2" and sheet.played_facts.reply_captured == "pawn"


def test_outcome(trap_game):
    assert outcome(trap_game, Color.WHITE) == "lost"
    assert outcome(trap_game, Color.BLACK) == "won"
