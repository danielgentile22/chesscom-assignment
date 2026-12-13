import json
import shutil
from pathlib import Path

import pytest

from coach.fetch import parse_game
from coach.models import Game, Side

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
