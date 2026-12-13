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
    MoveFacts,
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


def describe(board: chess.Board, square: chess.Square, with_color: bool = False) -> str:
    piece = board.piece_at(square)
    name = chess.piece_name(piece.piece_type) if piece else "empty square"
    owner = ""
    if piece and with_color:
        owner = "White's " if piece.color == chess.WHITE else "Black's "
    return f"{owner}{name} on {chess.square_name(square)}"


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


def move_facts(board: chess.Board, move: chess.Move, me: chess.Color) -> MoveFacts:
    """Facts about `move` played from `board`; pieces are named with their colour."""
    mover = board.turn
    captured = None
    if board.is_capture(move):
        if board.is_en_passant(move):
            side = "White's" if mover == chess.BLACK else "Black's"
            captured = f"{side} pawn"
        else:
            captured = describe(board, move.to_square, with_color=True)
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
            threatens.append(describe(after, square, with_color=True))
    defends = [
        describe(after, square, with_color=True)
        for square in after.attacks(move.to_square)
        if (target := after.piece_at(square))
        and target.color == mover
        and target.piece_type != chess.KING
        and after.attackers(not mover, square)
    ]
    return MoveFacts(
        san=board.san(move),
        by_reviewed_player=mover == me,
        is_check=board.gives_check(move),
        is_mate=after.is_checkmate(),
        captured=captured,
        threatens=threatens,
        defends=defends,
    )


def line_facts(board: chess.Board, line: EngineLine, me: chess.Color) -> LineFacts:
    """Facts about every move of `line`, played from `board`."""
    walk = board.copy()
    moves = []
    for san in line.pv_san:
        move = walk.parse_san(san)
        moves.append(move_facts(walk, move, me))
        walk.push(move)
    open_capture = None
    if moves and moves[-1].captured:
        square = walk.peek().to_square
        if any(m.to_square == square for m in walk.generate_legal_captures()):
            side = "White" if walk.turn == chess.WHITE else "Black"
            open_capture = f"{side} can recapture on {chess.square_name(square)}"
    return LineFacts(
        move_san=line.move_san,
        moves=moves,
        material_end=material(walk, me),
        open_capture=open_capture,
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

    allowed_lines: list[list[str]] = []
    for line in [moment.played, *moment.best_lines]:
        if line.pv_san not in allowed_lines:
            allowed_lines.append(list(line.pv_san))
    allowed = list(dict.fromkeys(san for line in allowed_lines for san in line))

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
        played_facts=line_facts(board, moment.played, me),
        best_facts=[line_facts(board, line, me) for line in moment.best_lines],
        allowed_moves=allowed,
        allowed_lines=allowed_lines,
    )


def build_fact_sheets(game: Game, analysis: GameAnalysis) -> list[FactSheet]:
    return [build_fact_sheet(game, analysis.color, m) for m in analysis.key_moments]
