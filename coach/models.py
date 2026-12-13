"""Typed data passed between pipeline stages. Terms follow GLOSSARY.md."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel


class Color(StrEnum):
    WHITE = "white"
    BLACK = "black"


class Side(BaseModel):
    username: str
    rating: int | None
    result: str  # Chess.com result code: "win", "checkmated", "resigned", "timeout", ...


class Game(BaseModel):
    """A finished standard-chess game from a Chess.com monthly archive."""

    id: str
    url: str
    pgn: str
    white: Side
    black: Side
    time_class: str  # bullet, blitz, rapid, daily
    time_control: str  # e.g. "180+2"
    end_time: int  # unix seconds
    rated: bool
    opening: str | None = None
    result: str  # "1-0", "0-1", "1/2-1/2"

    def color_of(self, username: str) -> Color:
        u = username.lower()
        if self.white.username.lower() == u:
            return Color.WHITE
        if self.black.username.lower() == u:
            return Color.BLACK
        raise ValueError(f"{username} did not play in game {self.id}")


class Classification(StrEnum):
    BLUNDER = "blunder"
    MISTAKE = "mistake"
    INACCURACY = "inaccuracy"
    ONLY_MOVE = "only_move"
    GOOD = "good"
    BEST = "best"
    BRILLIANT = "brilliant"

    @property
    def is_bad(self) -> bool:
        return self in (Classification.BLUNDER, Classification.MISTAKE, Classification.INACCURACY)


class EngineLine(BaseModel):
    """One candidate move with the engine's continuation, scored for the Reviewed player."""

    move_san: str
    move_uci: str
    win_pct: float  # Reviewed player's win probability after this move, 0-100
    score_cp: int | None  # centipawns for the Reviewed player; None when a mate is found
    mate_in: int | None  # positive: Reviewed player mates; negative: gets mated
    pv_san: list[str]  # the move itself followed by the engine's continuation


class KeyMoment(BaseModel):
    ply: int  # 0-based index of the move in the game
    move_number: int  # chess move number as printed, e.g. 23 for "23. Nf3" or "23... Nf6"
    color: Color
    fen_before: str
    played: EngineLine
    best_lines: list[EngineLine]  # engine's top moves, best first (up to 3)
    win_before: float
    win_after: float
    win_loss: float  # win_before - win_after, in percentage points
    only_move_gap: float | None  # best minus second-best win %, when 2+ lines exist
    classification: Classification
    clock_seconds: float | None  # Reviewed player's clock after the move, if recorded


class ReplayMove(BaseModel):
    """One actual move. Evaluation is White's, from the shallow pass."""

    number: int
    color: Color
    san: str
    uci: str
    fen: str
    clock: float | None
    cp: int | None
    mate: int | None
    best: str
    best_uci: str
    classification: Classification


class GameAnalysis(BaseModel):
    """Output of the Analyze stage for one game and one Reviewed player."""

    game_id: str
    username: str
    color: Color
    settings_key: str
    key_moments: list[KeyMoment]
    replay: list[ReplayMove]
    start_fen: str
    start_cp: int | None
    start_mate: int | None


class PieceNote(BaseModel):
    square: str
    piece: str  # e.g. "knight"
    attackers: list[str]  # e.g. ["bishop on b7"]


class MoveFacts(BaseModel):
    """Facts computed in code about one move inside an engine line."""

    san: str
    by_reviewed_player: bool
    is_check: bool
    is_mate: bool
    captured: str | None  # e.g. "Black's knight on d4"
    # pieces of the other side the moved piece now attacks that are undefended or worth more
    threatens: list[str]  # e.g. ["Black's queen on d8"]
    # pieces of the mover's own side the moved piece now defends that the other side attacks
    defends: list[str] = []  # e.g. ["White's knight on f3"]


class LineFacts(BaseModel):
    """Facts about every move of one engine line; moves[0] is the candidate move itself."""

    move_san: str
    moves: list[MoveFacts]
    material_end: int = 0  # Reviewed player minus opponent, in pawns, after the whole line
    # the line ends on a capture the other side can take back at once, e.g. "White can
    # recapture on c3", so material_end is a count in the middle of an exchange
    open_capture: str | None = None


class FactSheet(BaseModel):
    """Everything the coach may use for one Key moment. Nothing outside it may be mentioned."""

    # game level
    game_id: str
    game_url: str
    reviewed_player: str
    opponent: str
    color: Color
    player_rating: int | None
    opponent_rating: int | None
    time_control: str
    time_class: str
    opening: str | None
    result: str
    reviewed_player_outcome: str  # "won", "lost", "drew"

    # moment level
    moment: KeyMoment
    material_before: int  # Reviewed player minus opponent, in pawns
    material_after_line: int  # after the played move and the engine's best reply
    pieces_in_danger: list[
        PieceNote
    ]  # after the played move: attacked and undefended, or attacked by a cheaper piece
    played_facts: LineFacts
    best_facts: list[LineFacts]
    allowed_moves: list[str]  # every SAN move appearing in this sheet's lines
    # each line as a sequence: a run of moves the coach quotes must follow one of them in order
    allowed_lines: list[list[str]]
    # set only when `moment.played` is a Tried move: the move actually played in the game
    played_in_game: EngineLine | None = None
    played_in_game_facts: LineFacts | None = None
    played_in_game_classification: Classification | None = None


# ---------------------------------------------------------------- explain and verify


class Standing(StrEnum):
    """Who the position favours after the move, as the coach states it."""

    REVIEWED_PLAYER = "reviewed_player"
    BALANCED = "balanced"
    OPPONENT = "opponent"


class MomentExplanation(BaseModel):
    """What the Explain call returns for one Key moment (the Coaching explanation)."""

    headline: str
    what_happened: str
    why_it_matters: str
    lesson: str
    verdict: Classification  # must echo the Fact sheet's classification
    standing_after: Standing  # must agree with the engine's win probability after the move


class IssueKind(StrEnum):
    ILLEGAL_MOVE = "illegal_move"  # not legal anywhere in the Fact sheet's positions
    UNLISTED_MOVE = "unlisted_move"  # legal, but not among the Fact sheet's moves
    WRONG_VERDICT = "wrong_verdict"
    WRONG_STANDING = "wrong_standing"
    WRONG_LINE = "wrong_line"  # a run of moves that doesn't follow any single line in order


class Issue(BaseModel):
    kind: IssueKind
    detail: str
    move: str | None = None


class Verification(BaseModel):
    issues: list[Issue]
    moves_checked: list[str]

    @property
    def ok(self) -> bool:
        return not self.issues


class ReviewedMoment(BaseModel):
    fact_sheet: FactSheet
    explanation: MomentExplanation | None  # None if the model refused or failed twice
    verification: Verification | None
    attempts: int
    verified: bool  # False means show it as an Unverified explanation


class StudySuggestion(BaseModel):
    title: str
    why: str
    moment_move_numbers: list[int]  # the Key moments it comes from


class GameSummary(BaseModel):
    """What the Summarize call returns."""

    summary: str
    study_suggestions: list[StudySuggestion]


class VerifiedReview(BaseModel):
    """The finished Game review."""

    game: Game
    username: str
    color: Color
    moments: list[ReviewedMoment]
    summary: GameSummary | None
    model: str
    prompt_version: str
    analysis: GameAnalysis | None = None
