"""Tried moves: the player moves a piece at a Key moment and asks the coach about it.

The tried move is graded exactly like a game move outside the engine's top three: a deep
search restricted to that move from the Key moment position (run in the browser), compared
with the moment's own deep lines through the same classification code. Its Fact sheet makes
the tried move the subject and keeps the game move as one more line to compare against.
"""

from __future__ import annotations

import chess

from coach.analyze import DEFAULT_SETTINGS, SearchLine, Settings, _moment
from coach.facts import build_fact_sheet, line_facts
from coach.models import Color, FactSheet, Game, KeyMoment, ReviewedMoment


class TryError(ValueError):
    pass


def tried_moment(
    moment: KeyMoment, search: SearchLine, s: Settings = DEFAULT_SETTINGS
) -> KeyMoment:
    """A KeyMoment whose `played` line is the tried move, graded against the deep lines."""
    board = chess.Board(moment.fen_before)
    try:
        tried = search.line(board)
    except ValueError:
        raise TryError("The engine line isn't legal from this position.") from None
    if tried.move_uci == moment.played.move_uci:
        raise TryError("That's the move from the game; its explanation is already shown.")
    # One of the engine's own choices keeps its deep line, so the grade, the line and the
    # Fact sheet agree with the moment instead of a second, slightly different search.
    tried = next((ln for ln in moment.best_lines if ln.move_uci == tried.move_uci), tried)
    return _moment(moment.ply, board, moment.clock_seconds, tried, moment.best_lines, s)


def build_try_sheet(game: Game, color: Color, moment: KeyMoment, search: SearchLine) -> FactSheet:
    tried = tried_moment(moment, search)
    sheet = build_fact_sheet(game, color, tried)
    me = chess.WHITE if color == Color.WHITE else chess.BLACK
    game_line = moment.played
    if game_line.pv_san not in sheet.allowed_lines:
        sheet.allowed_lines.append(list(game_line.pv_san))
    sheet.allowed_moves = list(dict.fromkeys(m for line in sheet.allowed_lines for m in line))
    sheet.played_in_game = game_line
    sheet.played_in_game_facts = line_facts(chess.Board(moment.fen_before), game_line, me)
    sheet.played_in_game_classification = moment.classification
    return sheet


def search_for(moment: KeyMoment, uci: str) -> SearchLine:
    """The moment's own deep line for one of the engine's choices, as a restricted search."""
    line = next(ln for ln in moment.best_lines if ln.move_uci == uci)
    board = chess.Board(moment.fen_before)
    pv = []
    for san in line.pv_san:
        move = board.parse_san(san)
        pv.append(move.uci())
        board.push(move)
    mate = line.mate_in is not None
    return SearchLine(score=line.mate_in if mate else line.score_cp, mate=mate, pv=pv[:6])


def try_response(index: int, sheet: FactSheet, result: ReviewedMoment) -> dict:
    m = sheet.moment
    return {
        "moment": index,
        "move": m.played.move_san,
        "uci": m.played.move_uci,
        "classification": m.classification,
        "before": m.win_before,
        "after": m.win_after,
        "line": {"uci": m.played.move_uci, "moves": m.played.pv_san},
        "verified": result.verified,
        "issues": [i.detail for i in result.verification.issues] if result.verification else [],
        "explanation": result.explanation.model_dump() if result.explanation else None,
    }
