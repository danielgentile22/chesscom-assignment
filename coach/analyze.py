"""Stockfish scores the full replay, then deepens only the selected positions.

Both the CLI and browser use the same selection, grading and legal line reconstruction.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import os
import shutil
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

import chess
import chess.engine
import chess.pgn
from pydantic import BaseModel, Field

from coach.facts import material
from coach.models import (
    Classification,
    Color,
    EngineLine,
    Game,
    GameAnalysis,
    KeyMoment,
    ReplayMove,
)

Progress = Callable[[float], None]

# Lichess's conversion from centipawns to win probability (lichess.org/page/accuracy).
_WIN_K = 0.00368208
_MATE_CP = 100_000


@dataclass(frozen=True)
class Settings:
    pass1_depth: int = 12
    pass1_max_seconds: float = 0.5  # per position; whichever limit comes first
    pass1_multipv: int = 2
    pass2_depth: int = 18
    pass2_max_seconds: float = 4.0  # sharp positions can take 30 s+ to reach depth 18
    threads: int = 4  # more threads were no faster here and made results vary more
    pass2_multipv: int = 3
    inaccuracy: float = 10.0  # win-probability points lost
    mistake: float = 20.0
    blunder: float = 30.0
    only_move_gap: float = 20.0  # best minus second-best, win-probability points
    undecided_low: float = 10.0
    undecided_high: float = 90.0
    opening_skip_moves: int = 5  # the Reviewed player's first N moves never count
    key_moments: int = 3
    line_plies: int = 6  # length of each engine line, the move included

    def key(self) -> str:
        blob = json.dumps(asdict(self), sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()[:12]


DEFAULT_SETTINGS = Settings()


# ---------------------------------------------------------------- scoring


def win_pct_from_cp(cp: int) -> float:
    return 50 + 50 * (2 / (1 + math.exp(-_WIN_K * cp)) - 1)


def win_pct(score: chess.engine.PovScore, color: chess.Color) -> float:
    return win_pct_from_cp(score.pov(color).score(mate_score=_MATE_CP))


def classify(
    *,
    win_loss: float,
    played_is_best: bool,
    only_move_gap: float | None,
    win_before: float,
    legal_moves: int,
    s: Settings = DEFAULT_SETTINGS,
) -> Classification:
    if win_loss >= s.blunder:
        return Classification.BLUNDER
    if win_loss >= s.mistake:
        return Classification.MISTAKE
    if win_loss >= s.inaccuracy:
        return Classification.INACCURACY
    if (
        played_is_best
        and legal_moves > 1
        and only_move_gap is not None
        and only_move_gap >= s.only_move_gap
        and s.undecided_low <= win_before <= s.undecided_high
    ):
        return Classification.ONLY_MOVE
    return Classification.BEST if played_is_best else Classification.GOOD


def select_key_moments(moments: list[KeyMoment], n: int = 3) -> list[KeyMoment]:
    """Rank swings, preserve one strong find, then fill with instructive decisions."""
    strong = (Classification.ONLY_MOVE, Classification.BRILLIANT)

    def importance(m: KeyMoment) -> float:
        return (m.only_move_gap or 0) if m.classification in strong else m.win_loss

    ranked = sorted(
        (m for m in moments if m.classification.is_bad or m.classification in strong),
        key=importance,
        reverse=True,
    )
    chosen = ranked[:n]
    good = next((m for m in ranked if m.classification in strong), None)
    if chosen and good and good not in chosen:
        chosen[-1] = good
    # Positions where the best reply matters, then close decisions. Keep their true label.
    extras = sorted(
        (
            m
            for m in moments
            if m.classification in (Classification.BEST, Classification.GOOD)
            and len(m.best_lines) > 1
        ),
        key=lambda m: (m.only_move_gap or 0, m.win_loss),
        reverse=True,
    )
    for m in extras:
        if len(chosen) >= n:
            break
        if all(abs(m.ply - other.ply) >= 4 for other in chosen):
            chosen.append(m)
    for m in extras:
        if len(chosen) >= n:
            break
        if m not in chosen:
            chosen.append(m)
    return sorted(chosen, key=lambda m: m.ply)


# ---------------------------------------------------------------- engine


def engine_path() -> str:
    path = os.environ.get("STOCKFISH_PATH") or shutil.which("stockfish")
    if not path:
        raise RuntimeError("Stockfish not found: install it or set STOCKFISH_PATH")
    return path


def open_engine(s: Settings = DEFAULT_SETTINGS) -> chess.engine.SimpleEngine:
    engine = chess.engine.SimpleEngine.popen_uci(engine_path())
    engine.configure({"Threads": min(s.threads, os.cpu_count() or 1), "Hash": 256})
    return engine


class SearchLine(BaseModel):
    """Stockfish UCI scores are relative to the side to move."""

    score: int = Field(ge=-100000, le=100000)
    mate: bool
    pv: list[str] = Field(min_length=1, max_length=6)

    def white_score(self, turn: chess.Color) -> tuple[int | None, int | None]:
        value = self.score if turn else -self.score
        return (None, value) if self.mate else (value, None)

    def line(self, board: chess.Board) -> EngineLine:
        walk = board.copy(stack=False)
        sans = []
        for uci in self.pv:
            move = walk.parse_uci(uci)
            if not move:
                raise ValueError("Null move in engine line")
            sans.append(walk.san(move))
            walk.push(move)
        value = (1 if self.score > 0 else -1) * _MATE_CP if self.mate else self.score
        return EngineLine(
            move_uci=self.pv[0],
            move_san=sans[0],
            pv_san=sans,
            score_cp=None if self.mate else self.score,
            mate_in=self.score if self.mate else None,
            win_pct=round(win_pct_from_cp(value), 1),
        )


def read_game(game: Game) -> chess.pgn.Game:
    pgn = chess.pgn.read_game(io.StringIO(game.pgn))
    if pgn is None or pgn.errors:
        raise ValueError("Unreadable game")
    return pgn


def positions(pgn: chess.pgn.Game):
    board = pgn.board()
    yield board.copy()
    for move in pgn.mainline_moves():
        board.push(move)
        yield board.copy()


def _sacrifice(board: chess.Board, line: EngineLine) -> bool:
    """Conservative heuristic: best reply takes the offered piece, no quick recapture."""
    if len(line.pv_san) < 3 or board.legal_moves.count() < 2 or not 50 <= line.win_pct <= 90:
        return False
    walk = board.copy(stack=False)
    before = material(board, board.turn)
    offered = walk.push_san(line.pv_san[0])
    reply = walk.push_san(line.pv_san[1])
    if reply.to_square != offered.to_square or material(walk, board.turn) > before - 2:
        return False
    for san in line.pv_san[2:]:
        walk.push_san(san)
        if material(walk, board.turn) >= before:
            return False
    return True


def _moment(i, board, clock, played, lines, s) -> KeyMoment:
    best = lines[0]
    matches = played.move_uci == best.move_uci
    gap = round(best.win_pct - lines[1].win_pct, 1) if len(lines) > 1 else None
    loss = round(max(0, best.win_pct - played.win_pct), 1)
    grade = classify(
        win_loss=loss,
        played_is_best=matches,
        only_move_gap=gap,
        win_before=best.win_pct,
        legal_moves=board.legal_moves.count(),
        s=s,
    )
    if matches and _sacrifice(board, best):
        # A shallow sacrifice is shortlisted only. The final badge requires the deep pass.
        grade = Classification.BRILLIANT
    return KeyMoment(
        ply=i,
        move_number=board.fullmove_number,
        color=Color.WHITE if board.turn else Color.BLACK,
        fen_before=board.fen(),
        clock_seconds=clock,
        played=played,
        best_lines=lines,
        win_before=best.win_pct,
        win_after=played.win_pct,
        win_loss=loss,
        only_move_gap=gap,
        classification=grade,
    )


def _checked_lines(board, results, count):
    if not results or len(results) > count or len({r.pv[0] for r in results}) != len(results):
        raise ValueError("Missing or duplicate engine moves")
    return [r.line(board) for r in results]


def scan(
    game: Game, username: str, results: list[list[SearchLine]], s: Settings = DEFAULT_SETTINGS
) -> GameAnalysis:
    """Use a single score per position for the graph, always from White's perspective."""
    pgn = read_game(game)
    boards = list(positions(pgn))
    nodes = list(pgn.mainline())
    color = game.color_of(username)
    scores = []
    wins = []
    lines = []
    for board, group in zip(boards, results, strict=True):
        if board.is_game_over():
            mate = board.is_checkmate()
            scores.append((None, 0) if mate else (0, None))
            wins.append(0 if mate else 50)
            lines.append([])
        else:
            choices = _checked_lines(board, group, s.pass1_multipv)
            scores.append(group[0].white_score(board.turn))
            wins.append(choices[0].win_pct)
            lines.append(choices)

    replay, eligible, opening = [], [], []
    for i, node in enumerate(nodes):
        board, best = boards[i], lines[i][0]
        cp, mate = scores[i + 1]
        played = next((line for line in lines[i] if line.move_uci == node.move.uci()), None)
        if played is None:
            san = board.san(node.move)
            played = EngineLine(
                move_san=san,
                move_uci=node.move.uci(),
                pv_san=[san],
                score_cp=None,
                mate_in=None,
                win_pct=round(100 - wins[i + 1], 1),
            )
        m = _moment(i, board, node.clock(), played, lines[i], s)
        if m.color == color:
            (eligible if m.move_number > s.opening_skip_moves else opening).append(m)
        grade = (
            Classification.BEST
            if m.classification == Classification.BRILLIANT
            else m.classification
        )
        replay.append(
            ReplayMove(
                number=m.move_number,
                color=m.color,
                san=played.move_san,
                uci=played.move_uci,
                fen=boards[i + 1].fen(),
                clock=m.clock_seconds,
                cp=cp,
                mate=mate,
                best=best.move_san,
                best_uci=best.move_uci,
                classification=grade,
            )
        )
    selected = select_key_moments(eligible or opening, s.key_moments)
    return GameAnalysis(
        game_id=game.id,
        username=username.lower(),
        color=color,
        settings_key=s.key(),
        key_moments=selected,
        replay=replay,
        start_fen=boards[0].fen(),
        start_cp=scores[0][0],
        start_mate=scores[0][1],
    )


def deepen(
    analysis: GameAnalysis, results: list[list[SearchLine]], s: Settings = DEFAULT_SETTINGS
) -> GameAnalysis:
    """Keep the selected plies even if the deeper verdict changes."""
    moments = []
    for old, group in zip(analysis.key_moments, results, strict=True):
        board = chess.Board(old.fen_before)
        lines = _checked_lines(board, group, s.pass2_multipv + 1)
        played = next((line for line in lines if line.move_uci == old.played.move_uci), None)
        if not played:
            raise ValueError("Played move missing from deep search")
        m = _moment(old.ply, board, old.clock_seconds, played, lines[: s.pass2_multipv], s)
        move = analysis.replay[m.ply]
        move.classification = m.classification
        move.best = m.best_lines[0].move_san
        move.best_uci = m.best_lines[0].move_uci
        moments.append(m)
    analysis.key_moments = moments
    return analysis


def analyze_game(
    game: Game,
    username: str,
    s: Settings = DEFAULT_SETTINGS,
    progress: Progress | None = None,
    engine: chess.engine.SimpleEngine | None = None,
    use_cache: bool = True,
) -> GameAnalysis:
    """Native engine path for CLI and offline evaluations."""
    progress = progress or (lambda _f: None)
    cache = (
        Path(os.environ.get("COACH_CACHE_DIR", ".cache"))
        / "analysis"
        / (f"{game.id}-{username.lower()}-{s.key()}.json")
    )
    if use_cache and cache.exists():
        progress(1.0)
        return GameAnalysis.model_validate_json(cache.read_text())
    boards = list(positions(read_game(game)))
    own_engine = engine is None
    engine = engine or open_engine(s)

    def search(board, deep=False, root=None):
        if board.is_game_over():
            return []
        limit = (
            chess.engine.Limit(depth=s.pass2_depth, time=s.pass2_max_seconds)
            if deep
            else chess.engine.Limit(depth=s.pass1_depth, time=s.pass1_max_seconds)
        )
        infos = engine.analyse(
            board,
            limit,
            multipv=1 if root else (s.pass2_multipv if deep else s.pass1_multipv),
            root_moves=[root] if root else None,
        )
        lines = []
        for info in infos:
            score = info["score"].relative
            lines.append(
                SearchLine(
                    score=score.mate() if score.is_mate() else score.score(),
                    mate=score.is_mate(),
                    pv=[m.uci() for m in info["pv"][: s.line_plies]],
                )
            )
        return lines

    try:
        first = []
        for board in boards:
            first.append(search(board))
            progress(0.6 * len(first) / len(boards))
        analysis = scan(game, username, first, s)
        deep = []
        for m in analysis.key_moments:
            board = boards[m.ply]
            lines = search(board, True)
            if not any(line.pv[0] == m.played.move_uci for line in lines):
                lines.extend(search(board, True, board.parse_uci(m.played.move_uci)))
            deep.append(lines)
            progress(0.6 + 0.4 * len(deep) / len(analysis.key_moments))
        deepen(analysis, deep, s)
    finally:
        if own_engine:
            engine.quit()
    if use_cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(analysis.model_dump_json(indent=1))
    progress(1.0)
    return analysis
