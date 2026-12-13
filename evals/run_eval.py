"""Stage 7: grounded vs ungrounded explanations on the same Key moments.

    uv run python -m evals.run_eval select   # pick games once, saved to evals/games.json
    uv run python -m evals.run_eval run      # analyze, explain both ways, score, write report

Both conditions go through the same verifier against the same Fact sheet:
- grounded: the app's path (Fact sheet in the prompt), scored on its first answer and after
  the verifier's one retry;
- ungrounded: the game's move list and the move number only, no retry.
Model answers are cached, so a re-run re-scores without new model calls.
"""

from __future__ import annotations

import asyncio
import io
import json
import random
import sys
from collections import Counter
from pathlib import Path

import chess.pgn
from dotenv import load_dotenv

from coach.analyze import analyze_game
from coach.explain import (
    EXPLAIN_SYSTEM,
    CoachModel,
    explain_moment,
    explain_ungrounded,
    render_fact_sheet,
)
from coach.facts import build_fact_sheets
from coach.fetch import recent_games
from coach.models import FactSheet, Game, IssueKind, MomentExplanation
from coach.verify import follows_a_line, normalize, verify_explanation

HERE = Path(__file__).parent
GAMES = HERE / "games.json"
RESULTS = HERE / "results"

# One public player per rating band, sampled from a public Chess.com club by current rapid
# rating. Bands label the players in the report.
PLAYERS = {"~1100": "gmsqrvelius4004", "~1550": "gokusolo0", "~2200": "caffy564"}
GAMES_PER_PLAYER = 3
MIN_PLIES = 30  # skip very short games, which rarely have three Key moments


async def select() -> None:
    chosen = []
    for band, username in PLAYERS.items():
        games = [g for g in await recent_games(username) if g.pgn.count(".") >= MIN_PLIES // 2]
        for g in games[:GAMES_PER_PLAYER]:
            chosen.append({"band": band, "username": username, "game": g.model_dump()})
    GAMES.write_text(json.dumps(chosen, indent=1))
    print(f"saved {len(chosen)} games to {GAMES}")


def game_moves(game: Game) -> list[str]:
    """The moves actually played in the game, in order, normalized."""
    pgn = chess.pgn.read_game(io.StringIO(game.pgn))
    board, moves = pgn.board(), []
    for move in pgn.mainline_moves():
        moves.append(normalize(board.san(move)))
        board.push(move)
    return moves


def _record(
    condition, band, sheet: FactSheet, e: MomentExplanation | None, played: list[str], attempts=1
):
    """Score one explanation. A flagged move that was actually played in the game, or a run of
    moves that follows the game in order, counts as quoting the game, not as invented: the
    ungrounded prompt has the whole move list. (Whether it's quoted at the right moment isn't
    checked, which favours the baseline.)"""
    v = verify_explanation(e, sheet) if e else None
    issues = v.issues if v else []
    move_issues = [i for i in issues if i.kind in (IssueKind.UNLISTED_MOVE, IssueKind.ILLEGAL_MOVE)]
    invented = [i for i in move_issues if i.move not in played]
    line_issues = [i for i in issues if i.kind == IssueKind.WRONG_LINE]
    mixed = [i for i in line_issues if not follows_a_line(i.move.split(), [played])]
    kinds = Counter(i.kind for i in issues if not i.move)
    kinds.update(i.kind for i in invented + mixed)
    return {
        "condition": condition,
        "band": band,
        "game_id": sheet.game_id,
        "move": f"{sheet.moment.move_number}{'.' if sheet.color == 'white' else '...'}"
        f"{sheet.moment.played.move_san}",
        "classification": sheet.moment.classification.value,
        "answered": e is not None,
        "attempts": attempts,
        "moves_mentioned": len(v.moves_checked) if v else 0,
        "quoted_game_moves": len(move_issues) - len(invented) + len(line_issues) - len(mixed),
        "invented_moves": [i.move for i in invented],
        "mixed_runs": [i.move for i in mixed],
        "unlisted": kinds[IssueKind.UNLISTED_MOVE],
        "illegal": kinds[IssueKind.ILLEGAL_MOVE],
        "wrong_verdict": kinds[IssueKind.WRONG_VERDICT],
        "wrong_standing": kinds[IssueKind.WRONG_STANDING],
        "wrong_line": kinds[IssueKind.WRONG_LINE],
        "passed": bool(v and v.ok),
        "passed_allowing_game_moves": bool(v)
        and not invented
        and not mixed
        and not (kinds[IssueKind.WRONG_VERDICT] or kinds[IssueKind.WRONG_STANDING]),
        "issues": [i.model_dump() for i in v.issues] if v else [],
        "explanation": e.model_dump() if e else None,
    }


async def _moment(coach, sem, band, game, username, sheet):
    played = game_moves(game)
    async with sem:
        first = await coach.ask(
            EXPLAIN_SYSTEM,
            [{"role": "user", "content": render_fact_sheet(sheet)}],
            MomentExplanation,
        )  # cached: explain_moment's first call reuses this answer
        final = await explain_moment(coach, sheet)
        ungrounded = await explain_ungrounded(coach, game, sheet, username)
        engine_only = await explain_ungrounded(coach, game, sheet, username, engine=True)
    return [
        _record("grounded_first", band, sheet, first, played),
        _record("grounded_final", band, sheet, final.explanation, played, final.attempts),
        _record("engine_only", band, sheet, engine_only.explanation, played),
        _record("ungrounded", band, sheet, ungrounded.explanation, played),
    ]


async def run() -> None:
    entries = json.loads(GAMES.read_text())
    coach = CoachModel()
    sem = asyncio.Semaphore(6)
    tasks = []
    for n, entry in enumerate(entries, 1):
        game = Game.model_validate(entry["game"])
        print(f"[{n}/{len(entries)}] analyzing {game.id} for {entry['band']}", file=sys.stderr)
        analysis = await asyncio.to_thread(analyze_game, game, entry["username"])
        for sheet in build_fact_sheets(game, analysis):
            tasks.append(_moment(coach, sem, entry["band"], game, entry["username"], sheet))
    print(f"explaining {len(tasks)} Key moments", file=sys.stderr)
    records = [r for group in await asyncio.gather(*tasks) for r in group]
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "results.json").write_text(json.dumps(records, indent=1))
    report = render_report(records, coach.model)
    (RESULTS / "report.md").write_text(report)
    (RESULTS / "hand-check.md").write_text(render_hand_check(records))
    print(report)


CONDITIONS = [
    ("grounded_final", "Grounded, as shipped (after one retry)"),
    ("grounded_first", "Grounded, first answer"),
    ("engine_only", "Engine only (verdict and best line, no Fact sheet)"),
    ("ungrounded", "Ungrounded baseline"),
]


def _pct(a: int, b: int) -> str:
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "0/0"


def render_report(records: list[dict], model: str) -> str:
    moments = sum(r["condition"] == "ungrounded" for r in records)
    games = len({r["game_id"] for r in records})
    out = [
        "# Evaluation: grounded vs ungrounded explanations",
        "",
        f"{moments} Key moments from {games} games, three players (rapid ratings about 1100, "
        f"1550 and 2200). Model `{model}`. Every explanation is checked by the same verifier "
        "against the same Fact sheet.",
        "",
        "| | " + " | ".join(label for _, label in CONDITIONS) + " |",
        "|---|" + "---|" * len(CONDITIONS),
    ]
    rows = {
        "Passed every check, quoting the game allowed": lambda rs: _pct(
            sum(r["passed_allowing_game_moves"] for r in rs), len(rs)
        ),
        "Passed the app's own check (Fact sheet moves only)": lambda rs: _pct(
            sum(r["passed"] for r in rs), len(rs)
        ),
        "Moves mentioned": lambda rs: str(sum(r["moves_mentioned"] for r in rs)),
        "Outside the Fact sheet but played in the game (not counted as invented)": lambda rs: str(
            sum(r["quoted_game_moves"] for r in rs)
        ),
        "Invented, legal but never graded by the engine": lambda rs: str(
            sum(r["unlisted"] for r in rs)
        ),
        "Invented, illegal in every position of the moment": lambda rs: str(
            sum(r["illegal"] for r in rs)
        ),
        "Runs of moves spliced from different lines": lambda rs: str(
            sum(r["wrong_line"] for r in rs)
        ),
        "Explanations with an invented move": lambda rs: _pct(
            sum(bool(r["unlisted"] or r["illegal"]) for r in rs), len(rs)
        ),
        "Verdict contradicts the engine": lambda rs: _pct(
            sum(r["wrong_verdict"] for r in rs), len(rs)
        ),
        "Standing contradicts the engine": lambda rs: _pct(
            sum(r["wrong_standing"] for r in rs), len(rs)
        ),
        "No answer (refused or failed)": lambda rs: str(sum(not r["answered"] for r in rs)),
    }
    for name, fn in rows.items():
        cells = [fn([r for r in records if r["condition"] == c]) for c, _ in CONDITIONS]
        out.append(f"| {name} | " + " | ".join(cells) + " |")

    out += [
        "",
        "## By rating band (explanations with an invented move)",
        "",
        "| Band | Grounded | Engine only | Ungrounded |",
        "|---|---|---|---|",
    ]
    for band in sorted({r["band"] for r in records}):
        cells = []
        for c in ("grounded_final", "engine_only", "ungrounded"):
            rs = [r for r in records if r["condition"] == c and r["band"] == band]
            cells.append(_pct(sum(bool(r["unlisted"] or r["illegal"]) for r in rs), len(rs)))
        out.append(f"| {band} | " + " | ".join(cells) + " |")
    retried = [r for r in records if r["condition"] == "grounded_final" and r["attempts"] > 1]
    out += ["", f"Grounded answers that needed the retry: {len(retried)} of {moments}."]
    return "\n".join(out) + "\n"


def render_hand_check(records: list[dict], n: int = 5) -> str:
    """Five moments, all three conditions side by side, for reading by hand."""
    by_key: dict[tuple, dict] = {}
    for r in records:
        by_key.setdefault((r["game_id"], r["move"]), {})[r["condition"]] = r
    keys = sorted(by_key)
    random.Random(13).shuffle(keys)
    out = ["# Hand check", "", "Five Key moments picked at random (seed 13).", ""]
    for key in keys[:n]:
        pair = by_key[key]
        g = pair["grounded_final"]
        out.append(f"## {g['game_id']} {g['move']} ({g['classification']}, {g['band']})\n")
        for c in ("grounded_final", "engine_only", "ungrounded"):
            r, e = pair[c], pair[c]["explanation"]
            out.append(f"**{c}** (passed: {r['passed']})\n")
            if e:
                out.append(
                    f"> {e['headline']}\n>\n> {e['what_happened']}\n>\n> "
                    f"{e['why_it_matters']}\n>\n> Lesson: {e['lesson']}\n"
                )
            for i in r["issues"]:
                flagged = r["invented_moves"] + r["mixed_runs"]
                quoted = i["move"] and i["kind"] in ("unlisted_move", "illegal_move", "wrong_line")
                quoted = quoted and i["move"] not in flagged
                note = " (played in the game, not counted as invented)" if quoted else ""
                out.append(f"- {i['kind']}: {i['detail']}{note}")
            out.append("")
    return "\n".join(out)


def main() -> None:
    load_dotenv()
    command = sys.argv[1] if len(sys.argv) > 1 else "run"
    asyncio.run(select() if command == "select" else run())


if __name__ == "__main__":
    main()
