"""Command line: `uv run python -m coach games <username>` and `... review <username> <game>`."""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import UTC, datetime

from dotenv import load_dotenv

from coach.fetch import recent_games
from coach.models import Color, VerifiedReview
from coach.review import review_by_id


def _print_games(username: str) -> None:
    games = asyncio.run(recent_games(username))
    for i, g in enumerate(games, 1):
        me = g.color_of(username)
        opp = g.black if me == Color.WHITE else g.white
        when = datetime.fromtimestamp(g.end_time, UTC).strftime("%Y-%m-%d")
        print(
            f"{i:2}. {g.id:22} {when} {g.time_class:6} vs {opp.username} ({opp.rating}) {g.result}"
        )


def _print_review(r: VerifiedReview) -> None:
    print(f"\n{r.game.url}  ({r.username} as {r.color.value}, model {r.model})\n")
    for rm in r.moments:
        m, e = rm.fact_sheet.moment, rm.explanation
        dots = "." if m.color == Color.WHITE else "..."
        mark = "" if rm.verified else "  [UNVERIFIED]"
        print(f"== {m.move_number}{dots}{m.played.move_san}  {m.classification.value}{mark}")
        if e is None:
            print("   (no explanation)")
            continue
        print(
            f"   {e.headline}\n   {e.what_happened}\n   {e.why_it_matters}\n   Lesson: {e.lesson}"
        )
        print(f"   attempts: {rm.attempts}; moves checked: {rm.verification.moves_checked}")
        for issue in rm.verification.issues:
            print(f"   ! {issue.kind.value}: {issue.detail}")
        print()
    if r.summary:
        print(f"Summary: {r.summary.summary}")
        for s in r.summary.study_suggestions:
            print(f" - {s.title}: {s.why} (moves {s.moment_move_numbers})")


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(prog="coach")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("games").add_argument("username")
    rev = sub.add_parser("review")
    rev.add_argument("username")
    rev.add_argument("game", help="game id such as live-123, or its number in `games`")
    args = parser.parse_args()

    if args.command == "games":
        _print_games(args.username)
        return
    game_id = args.game
    if game_id.isdigit() and int(game_id) <= 20:
        game_id = asyncio.run(recent_games(args.username))[int(game_id) - 1].id

    def progress(stage: str, f: float) -> None:
        print(f"\r{stage:12} {f:4.0%}", end="", file=sys.stderr, flush=True)

    _print_review(asyncio.run(review_by_id(args.username, game_id, progress=progress)))


if __name__ == "__main__":
    main()
