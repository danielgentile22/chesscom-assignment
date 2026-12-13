import json
import shutil
from pathlib import Path

import chess
import pytest

from coach.facts import build_fact_sheet
from coach.fetch import parse_game
from coach.models import Classification, Color, EngineLine, FactSheet, Game, KeyMoment, Side

FIXTURES = Path(__file__).parent / "fixtures"

# Blackburne Shilling trap: White grabs the e5 pawn and the f7 pawn, then gets mated.
TRAP_PGN = """[Event "Fixture"]
[White "trapped"]
[Black "trapper"]
[Result "0-1"]

1. e4 e5 2. Nf3 Nc6 3. Bc4 Nd4 4. Nxe5 Qg5 5. Nxf7 Qxg2 6. Rf1 Qxe4+ 7. Be2 Nf3# 0-1
"""


@pytest.fixture
def blitz_game() -> Game:
    return parse_game(json.loads((FIXTURES / "archive_entry_blitz.json").read_text()))


@pytest.fixture
def trap_game() -> Game:
    return Game(
        id="fixture-trap",
        url="https://www.chess.com/game/live/0",
        pgn=TRAP_PGN,
        white=Side(username="trapped", rating=900, result="checkmated"),
        black=Side(username="trapper", rating=950, result="win"),
        time_class="rapid",
        time_control="600",
        end_time=0,
        rated=True,
        opening="Italian Game Blackburne Shilling Gambit",
        result="0-1",
    )


needs_engine = pytest.mark.skipif(shutil.which("stockfish") is None, reason="needs Stockfish")


TRAP_FEN = "r1b1kbnr/pppp1ppp/8/4N1q1/2BnP3/8/PPPP1PPP/RNBQK2R w KQkq - 1 5"


def trap_moment() -> KeyMoment:
    played = EngineLine(
        move_san="Nxf7",
        move_uci="e5f7",
        win_pct=5,
        score_cp=-900,
        mate_in=None,
        pv_san=["Nxf7", "Qxg2", "Rf1", "Qxe4+"],
    )
    best = EngineLine(
        move_san="Bxf7+",
        move_uci="c4f7",
        win_pct=55,
        score_cp=40,
        mate_in=None,
        pv_san=["Bxf7+", "Ke7", "O-O"],
    )
    return KeyMoment(
        ply=8,
        move_number=5,
        color=Color.WHITE,
        fen_before=chess.Board(TRAP_FEN).fen(),
        played=played,
        best_lines=[best, played],
        win_before=55,
        win_after=5,
        win_loss=50,
        only_move_gap=None,
        classification=Classification.BLUNDER,
        clock_seconds=312.0,
    )


@pytest.fixture
def trap_sheet(trap_game) -> FactSheet:
    return build_fact_sheet(trap_game, Color.WHITE, trap_moment())
