"""Stage 5: check a Coaching explanation against its Fact sheet. Code only, no model calls.

The coach is told to write every move in backticks. Each backticked move must be one of the
Fact sheet's moves (all of which the engine graded). As a backstop, unmistakable moves written
without backticks (piece moves, captures, castling) are checked too. Bare pawn pushes such as
"e4" can't be told apart from square names in prose, so those are only caught in backticks.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

import chess

from coach.models import (
    FactSheet,
    Issue,
    IssueKind,
    MomentExplanation,
    Standing,
    Verification,
)

_BACKTICKED = re.compile(r"`([^`]+)`")
_SAN = re.compile(
    r"^(?:O-O(?:-O)?|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h](?:x[a-h])?[1-8](?:=[QRBN])?)[+#]?$"
)
_BARE_MOVE = re.compile(
    r"(?<![`\w-])((?:O-O(?:-O)?|0-0(?:-0)?|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h]x[a-h][1-8])"
    r"(?:=[QRBN])?[+#]?)(?![`\w-])"
)
_MOVE_NUMBER = re.compile(r"^\d+\.(?:\.\.)?\s*")

STANDING_HIGH = 60.0
STANDING_LOW = 40.0


def expected_standing(win_pct: float) -> Standing:
    if win_pct >= STANDING_HIGH:
        return Standing.REVIEWED_PLAYER
    if win_pct <= STANDING_LOW:
        return Standing.OPPONENT
    return Standing.BALANCED


def normalize(token: str) -> str:
    """'18...Nxe5+!' -> 'Nxe5'; '0-0' -> 'O-O'."""
    token = _MOVE_NUMBER.sub("", token.strip())
    token = token.rstrip("!?").rstrip("+#")
    return token.replace("0-0-0", "O-O-O").replace("0-0", "O-O")


def mentioned_moves(text: str) -> list[str]:
    """Every chess move the text mentions, normalized, in order of appearance."""
    found: list[str] = []
    for chunk in _BACKTICKED.findall(text):
        for token in chunk.split():
            move = normalize(token)
            if _SAN.match(move):
                found.append(move)
    outside = _BACKTICKED.sub(" ", text)
    found.extend(normalize(m) for m in _BARE_MOVE.findall(outside))
    return found


def mentioned_runs(text: str) -> list[list[str]]:
    """Runs of two or more moves quoted together: in one pair of backticks, or in backticked
    pieces separated only by spaces (`Nxe3` `Rxe3`). A comma, a word or a new line breaks a
    run."""
    runs: list[list[str]] = []
    current: list[str] = []
    last_end = None
    for match in _BACKTICKED.finditer(text):
        gap = text[last_end : match.start()] if last_end is not None else ""
        if gap.strip() or "\n" in gap:
            runs.append(current)
            current = []
        current += [m for t in match.group(1).split() if _SAN.match(m := normalize(t))]
        last_end = match.end()
    runs.append(current)
    return [run for run in runs if len(run) >= 2]


def follows_a_line(run: list[str], lines: Iterable[list[str]]) -> bool:
    """True if `run` appears as consecutive moves, in order, within a single line."""
    n = len(run)
    for line in lines:
        moves = [normalize(m) for m in line]
        if any(moves[i : i + n] == run for i in range(len(moves) - n + 1)):
            return True
    return False


def _positions(sheet: FactSheet) -> list[chess.Board]:
    """The root position plus every position reached along the Fact sheet's lines."""
    root = chess.Board(sheet.moment.fen_before)
    seen = {root.fen(): root}
    extra = [sheet.played_in_game] if sheet.played_in_game else []
    for line in [sheet.moment.played, *sheet.moment.best_lines, *extra]:
        board = root.copy()
        for san in line.pv_san:
            board.push_san(san)
            seen.setdefault(board.fen(), board.copy())
    return list(seen.values())


def _legal_somewhere(move: str, boards: Iterable[chess.Board]) -> bool:
    for board in boards:
        try:
            board.parse_san(move)
            return True
        except ValueError:
            continue
    return False


def check_moves(text: str, sheets: list[FactSheet]) -> tuple[list[Issue], list[str]]:
    """Check every move in `text` against the given Fact sheets: each move must appear in one of
    their lines, and each run of moves must follow a single line in order."""
    allowed = {normalize(m) for s in sheets for m in s.allowed_moves}
    boards = [b for s in sheets for b in _positions(s)]
    moves = mentioned_moves(text)
    issues: list[Issue] = []
    for move in dict.fromkeys(moves):  # each distinct move once
        if move in allowed:
            continue
        if _legal_somewhere(move, boards):
            issues.append(
                Issue(
                    kind=IssueKind.UNLISTED_MOVE,
                    move=move,
                    detail=f"`{move}` is not in the fact sheet's moves, so the engine never "
                    "graded it. Use only moves from the fact sheet.",
                )
            )
        else:
            issues.append(
                Issue(
                    kind=IssueKind.ILLEGAL_MOVE,
                    move=move,
                    detail=f"`{move}` is not a legal move in any position of this moment.",
                )
            )
    lines = [line for s in sheets for line in s.allowed_lines]
    for run in mentioned_runs(text):
        if all(m in allowed for m in run) and not follows_a_line(run, lines):
            quoted = " ".join(run)
            issues.append(
                Issue(
                    kind=IssueKind.WRONG_LINE,
                    move=quoted,
                    detail=f"`{quoted}` is not a run of consecutive moves in any one engine line. "
                    "Quote a line in its exact order, or mention the moves separately.",
                )
            )
    return issues, moves


def explanation_text(e: MomentExplanation) -> str:
    return "\n".join([e.headline, e.what_happened, e.why_it_matters, e.lesson])


def verify_explanation(e: MomentExplanation, sheet: FactSheet) -> Verification:
    issues, moves = check_moves(explanation_text(e), [sheet])
    moment = sheet.moment
    if e.verdict != moment.classification:
        issues.append(
            Issue(
                kind=IssueKind.WRONG_VERDICT,
                detail=f"The verdict must be '{moment.classification.value}', as the fact sheet "
                f"says, not '{e.verdict.value}'.",
            )
        )
    standing = expected_standing(moment.win_after)
    if e.standing_after != standing:
        issues.append(
            Issue(
                kind=IssueKind.WRONG_STANDING,
                detail=f"After the move the engine gives the reviewed player a "
                f"{moment.win_after:.0f}% win chance, so standing_after must be "
                f"'{standing.value}', not '{e.standing_after.value}'.",
            )
        )
    return Verification(issues=issues, moves_checked=moves)


def feedback(v: Verification) -> str:
    """The correction message sent back to the model on a retry."""
    lines = "\n".join(f"- {i.detail}" for i in v.issues)
    return (
        "Your explanation failed the fact check:\n"
        f"{lines}\n"
        "Rewrite it so that it fixes every problem above and still follows all the rules."
    )
