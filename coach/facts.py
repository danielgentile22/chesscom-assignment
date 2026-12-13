"""Stage 3: build a Fact sheet for each Key moment.

Everything here is computed in code from the game and the engine's output, so the coach
gets concrete, true statements to build on instead of reading the board itself.
"""

from __future__ import annotations

import chess

from coach.models import (
    Color,
    EngineLine,
    FactSheet,
    Game,
    GameAnalysis,
    KeyMoment,
    LineFacts,
    PieceNote,
)

PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}

_DRAW_RESULTS = {
    "agreed",
    "repetition",
    "stalemate",
    "insufficient",
    "50move",
    "timevsinsufficient",
}


def describe(board: chess.Board, square: chess.Square) -> str:
    piece = board.piece_at(square)
    name = chess.piece_name(piece.piece_type) if piece else "empty square"
    return f"{name} on {chess.square_name(square)}"


def material(board: chess.Board, color: chess.Color) -> int:
    """Material of `color` minus the opponent's, in pawns."""
    total = 0
    for piece in board.piece_map().values():
        value = PIECE_VALUES[piece.piece_type]
        total += value if piece.color == color else -value
    return total


def pieces_in_danger(board: chess.Board, color: chess.Color) -> list[PieceNote]:
    """`color`'s pieces that are attacked and undefended, or attacked by a cheaper piece."""
    notes = []
    for square, piece in board.piece_map().items():
        if piece.color != color or piece.piece_type == chess.KING:
            continue
        attackers = board.attackers(not color, square)
        if not attackers:
            continue
        defended = bool(board.attackers(color, square))
        cheapest = min(PIECE_VALUES[board.piece_type_at(a)] or 100 for a in attackers)
        if not defended or cheapest < PIECE_VALUES[piece.piece_type]:
            notes.append(
                PieceNote(
                    square=chess.square_name(square),
                    piece=chess.piece_name(piece.piece_type),
                    attackers=[describe(board, a) for a in sorted(attackers)],
                )
            )
    return notes


def _captured(board: chess.Board, move: chess.Move) -> str | None:
    if not board.is_capture(move):
        return None
    if board.is_en_passant(move):
        return "pawn"
    piece = board.piece_at(move.to_square)
    return chess.piece_name(piece.piece_type) if piece else None


def line_facts(board: chess.Board, line: EngineLine) -> LineFacts:
    """Facts about one candidate move played from `board`."""
    move = board.parse_san(line.move_san)
    mover = board.turn
    after = board.copy()
    after.push(move)

    moved_value = PIECE_VALUES[after.piece_type_at(move.to_square)] or 100
    threatens = []
    for square in after.attacks(move.to_square):
        target = after.piece_at(square)
        if target is None or target.color == mover or target.piece_type == chess.KING:
            continue
        loose = not after.attackers(not mover, square)
        if loose or PIECE_VALUES[target.piece_type] > moved_value:
            threatens.append(describe(after, square))

    reply_san = line.pv_san[1] if len(line.pv_san) > 1 else None
    reply = after.parse_san(reply_san) if reply_san else None
    return LineFacts(
        move_san=line.move_san,
        is_check=board.gives_check(move),
        is_capture=board.is_capture(move),
        captured=_captured(board, move),
        is_mate=after.is_checkmate(),
        threatens=threatens,
        reply_san=reply_san,
        reply_is_capture=bool(reply and after.is_capture(reply)),
        reply_captured=_captured(after, reply) if reply else None,
    )


def outcome(game: Game, color: Color) -> str:
    code = (game.white if color == Color.WHITE else game.black).result
    if code == "win":
        return "won"
    if code in _DRAW_RESULTS:
        return "drew"
    return "lost"


def build_fact_sheet(game: Game, color: Color, moment: KeyMoment) -> FactSheet:
    board = chess.Board(moment.fen_before)
    me = chess.WHITE if color == Color.WHITE else chess.BLACK
    player, opp = (game.white, game.black) if color == Color.WHITE else (game.black, game.white)

    after_move = board.copy()
    after_move.push_san(moment.played.move_san)
    after_reply = after_move.copy()
    if len(moment.played.pv_san) > 1:
        after_reply.push_san(moment.played.pv_san[1])

    allowed: list[str] = []
    for line in [moment.played, *moment.best_lines]:
        for san in line.pv_san:
            if san not in allowed:
                allowed.append(san)

    return FactSheet(
        game_id=game.id,
        game_url=game.url,
        reviewed_player=player.username,
        opponent=opp.username,
        color=color,
        player_rating=player.rating,
        opponent_rating=opp.rating,
        time_control=game.time_control,
        time_class=game.time_class,
        opening=game.opening,
        result=game.result,
        reviewed_player_outcome=outcome(game, color),
        moment=moment,
        material_before=material(board, me),
        material_after_line=material(after_reply, me),
        pieces_in_danger=pieces_in_danger(after_move, me),
        played_facts=line_facts(board, moment.played),
        best_facts=[line_facts(board, line) for line in moment.best_lines],
        allowed_moves=allowed,
    )


def build_fact_sheets(game: Game, analysis: GameAnalysis) -> list[FactSheet]:
    return [build_fact_sheet(game, analysis.color, m) for m in analysis.key_moments]
