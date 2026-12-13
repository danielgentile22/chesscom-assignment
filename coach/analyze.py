"""Stage 2: find a game's Key moments with Stockfish.

Two passes (see docs/PLAN.md): a cheap pass over every move to find candidates, then a deep
pass with the engine's top 3 moves on those candidates only. Every number the coach later
sees comes from the deep pass.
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

from coach.models import Classification, Color, EngineLine, Game, GameAnalysis, KeyMoment

Progress = Callable[[float], None]

# Lichess's conversion from centipawns to win probability (lichess.org/page/accuracy).
_WIN_K = 0.00368208
_MATE_CP = 100_000


@dataclass(frozen=True)
class Settings:
    pass1_depth: int = 12
    pass1_max_seconds: float = 0.5  # per position; whichever limit comes first
    pass1_multipv: int = 2  # on the Reviewed player's turns, to spot Only move candidates
    pass2_depth: int = 18
    pass2_max_seconds: float = 4.0  # sharp positions can take 30 s+ to reach depth 18
    threads: int = 4  # more threads were no faster here and made results vary more
    pass2_multipv: int = 3
    pass2_bad_candidates: int = 7
    pass2_only_candidates: int = 3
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
    return Classification.GOOD


def _magnitude(m: KeyMoment) -> float:
    if m.classification == Classification.ONLY_MOVE:
        return m.only_move_gap or 0.0
    return m.win_loss


def select_key_moments(moments: list[KeyMoment], n: int = 3) -> list[KeyMoment]:
    """Up to n moments, largest first, keeping the best Only move if the game has one."""
    ranked = sorted(
        (m for m in moments if m.classification != Classification.GOOD),
        key=_magnitude,
        reverse=True,
    )
    chosen: list[KeyMoment] = []
    only_moves = [m for m in ranked if m.classification == Classification.ONLY_MOVE]
    if only_moves:
        chosen.append(only_moves[0])
    for m in ranked:
        if len(chosen) >= n:
            break
        if m not in chosen:
            chosen.append(m)
    return sorted(chosen[:n], key=lambda m: m.ply)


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


def _line(
    board: chess.Board, info: chess.engine.InfoDict, color: chess.Color, plies: int
) -> EngineLine:
    pv = info.get("pv") or []
    walk = board.copy()
    sans: list[str] = []
    for move in pv[:plies]:
        sans.append(walk.san(move))
        walk.push(move)
    score = info["score"].pov(color)
    return EngineLine(
        move_san=sans[0],
        move_uci=pv[0].uci(),
        win_pct=round(win_pct(info["score"], color), 1),
        score_cp=score.score(),
        mate_in=score.mate(),
        pv_san=sans,
    )


def _terminal_win(board: chess.Board, color: chess.Color) -> float | None:
    if board.is_checkmate():
        return 0.0 if board.turn == color else 100.0
    if board.is_game_over(claim_draw=False):
        return 50.0
    return None


# ---------------------------------------------------------------- passes


@dataclass
class _Ply:
    ply: int
    move: chess.Move
    board: chess.Board  # position before the move
    clock: float | None
    win_before: float  # Reviewed player's win %, pass 1
    win_after: float
    played_is_best: bool
    gap: float | None


def _pass1(
    engine: chess.engine.SimpleEngine,
    game: chess.pgn.Game,
    color: chess.Color,
    s: Settings,
    progress: Progress,
) -> list[_Ply]:
    nodes = list(game.mainline())
    board = game.board()
    # Reviewed player's win % at each position, plus the top moves where it's their turn
    wins: list[float] = []
    tops: list[list[tuple[str, float]]] = []
    for node in [None, *nodes]:
        if node is not None:
            board.push(node.move)
        terminal = _terminal_win(board, color)
        if terminal is not None:
            wins.append(terminal)
            tops.append([])
        else:
            mpv = s.pass1_multipv if board.turn == color else 1
            infos = engine.analyse(
                board,
                chess.engine.Limit(depth=s.pass1_depth, time=s.pass1_max_seconds),
                multipv=mpv,
            )
            wins.append(win_pct(infos[0]["score"], color))
            tops.append(
                [(i["pv"][0].uci(), win_pct(i["score"], color)) for i in infos if i.get("pv")]
            )
        progress(0.4 * len(wins) / (len(nodes) + 1))

    plies: list[_Ply] = []
    board = game.board()
    for i, node in enumerate(nodes):
        if board.turn == color:
            top = tops[i]
            best = top[0][0] if top else None
            gap = top[0][1] - top[1][1] if len(top) >= 2 else None
            plies.append(
                _Ply(
                    ply=i,
                    move=node.move,
                    board=board.copy(),
                    clock=node.clock(),
                    win_before=wins[i],
                    win_after=wins[i + 1],
                    played_is_best=node.move.uci() == best,
                    gap=gap,
                )
            )
        board.push(node.move)
    return plies


def _candidates(plies: list[_Ply], s: Settings) -> list[_Ply]:
    eligible = [p for p in plies if p.board.fullmove_number > s.opening_skip_moves]
    bad = sorted(
        (p for p in eligible if p.win_before - p.win_after >= s.inaccuracy),
        key=lambda p: p.win_before - p.win_after,
        reverse=True,
    )[: s.pass2_bad_candidates]
    # looser gap in pass 1: the deep pass decides
    only = sorted(
        (
            p
            for p in eligible
            if p.played_is_best
            and p.gap is not None
            and p.gap >= s.only_move_gap / 2
            and s.undecided_low <= p.win_before <= s.undecided_high
            and p.board.legal_moves.count() > 1
        ),
        key=lambda p: p.gap or 0.0,
        reverse=True,
    )[: s.pass2_only_candidates]
    return sorted({p.ply: p for p in bad + only}.values(), key=lambda p: p.ply)


def _pass2(
    engine: chess.engine.SimpleEngine, p: _Ply, color: chess.Color, s: Settings
) -> KeyMoment:
    limit = chess.engine.Limit(depth=s.pass2_depth, time=s.pass2_max_seconds)
    infos = engine.analyse(p.board, limit, multipv=s.pass2_multipv)
    lines = [_line(p.board, i, color, s.line_plies) for i in infos if i.get("pv")]
    played = next((ln for ln in lines if ln.move_uci == p.move.uci()), None)
    if played is None:
        info = engine.analyse(p.board, limit, root_moves=[p.move])
        played = _line(p.board, info, color, s.line_plies)

    win_before = lines[0].win_pct
    win_loss = round(max(0.0, win_before - played.win_pct), 1)
    gap = round(lines[0].win_pct - lines[1].win_pct, 1) if len(lines) >= 2 else None
    played_is_best = played.move_uci == lines[0].move_uci
    return KeyMoment(
        ply=p.ply,
        move_number=p.board.fullmove_number,
        color=Color.WHITE if color == chess.WHITE else Color.BLACK,
        fen_before=p.board.fen(),
        played=played,
        best_lines=lines,
        win_before=win_before,
        win_after=played.win_pct,
        win_loss=win_loss,
        only_move_gap=gap,
        classification=classify(
            win_loss=win_loss,
            played_is_best=played_is_best,
            only_move_gap=gap,
            win_before=win_before,
            legal_moves=p.board.legal_moves.count(),
            s=s,
        ),
        clock_seconds=p.clock,
    )


# ---------------------------------------------------------------- entry point


def _cache_dir() -> Path:
    return Path(os.environ.get("COACH_CACHE_DIR", ".cache")) / "analysis"


def analyze_game(
    game: Game,
    username: str,
    s: Settings = DEFAULT_SETTINGS,
    progress: Progress | None = None,
    engine: chess.engine.SimpleEngine | None = None,
    use_cache: bool = True,
) -> GameAnalysis:
    """Pick the Reviewed player's Key moments in `game`. Blocking; results cached on disk."""
    progress = progress or (lambda _f: None)
    color = game.color_of(username)
    cache = _cache_dir() / f"{game.id}-{username.lower()}-{s.key()}.json"
    if use_cache and cache.exists():
        progress(1.0)
        return GameAnalysis.model_validate_json(cache.read_text())

    pgn = chess.pgn.read_game(io.StringIO(game.pgn))
    if pgn is None:
        raise ValueError(f"unreadable PGN for game {game.id}")
    chess_color = chess.WHITE if color == Color.WHITE else chess.BLACK

    own_engine = engine is None
    engine = engine or open_engine(s)
    try:
        plies = _pass1(engine, pgn, chess_color, s, progress)
        candidates = _candidates(plies, s)
        moments = []
        for n, p in enumerate(candidates, 1):
            moments.append(_pass2(engine, p, chess_color, s))
            progress(0.4 + 0.6 * n / len(candidates))
    finally:
        if own_engine:
            engine.quit()

    analysis = GameAnalysis(
        game_id=game.id,
        username=username.lower(),
        color=color,
        settings_key=s.key(),
        key_moments=select_key_moments(moments, s.key_moments),
    )
    if use_cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(analysis.model_dump_json(indent=1))
    progress(1.0)
    return analysis
