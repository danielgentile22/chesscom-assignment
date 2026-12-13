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
from coach.models import Color, FactSheet, Game, KeyMoment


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
