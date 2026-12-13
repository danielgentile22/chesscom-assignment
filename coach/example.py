"""The bundled example review, rebuilt from committed inputs.

    uv run python -m coach.example     # needs ANTHROPIC_API_KEY; rewrites the outputs below

Inputs in coach/example/: the game (game.json) and the browser engine's results for it
(search.json), so the analysis is identical on every machine. Outputs:
- coach/static/example.json: the review the page shows, coached with the current prompt;
- coach/example/tries.json: Tried move explanations for each Key moment's engine choices,
  so "Explain this move" works in the example without an API key.
"""

from __future__ import annotations

import asyncio
import json
from functools import cache
from pathlib import Path

from dotenv import load_dotenv
from fastapi.encoders import jsonable_encoder

from coach.analyze import deepen
from coach.models import Game, GameAnalysis

HERE = Path(__file__).with_name("example")
STATIC = Path(__file__).with_name("static") / "example.json"


@cache
def example() -> tuple[Game, GameAnalysis]:
    """The example's game and analysis, recomputed from the committed engine results."""
    from coach.app import CompletedSearch  # the app imports this module

    game = Game.model_validate_json((HERE / "game.json").read_text())
    search = CompletedSearch.model_validate_json((HERE / "search.json").read_text())
    return game, deepen(search.analyze(game), search.deep)


@cache
def shipped_tries() -> dict[str, dict]:
    """Pre-explained Tried moves, keyed "moment index:uci"."""
    path = HERE / "tries.json"
    return json.loads(path.read_text()) if path.exists() else {}


async def build() -> None:
    from coach.app import review_view
    from coach.explain import CoachModel, explain_moment
    from coach.review import review_game
    from coach.tries import build_try_sheet, search_for, try_response

    game, analysis = example()
    username = analysis.username
    coach = CoachModel()
    result = await review_game(game, username, coach=coach, analysis=analysis)

    tries: dict[str, dict] = {}
    ready: dict[int, list[str]] = {}
    for i, m in enumerate(analysis.key_moments):
        for line in m.best_lines:
            if line.move_uci == m.played.move_uci:
                continue
            sheet = build_try_sheet(game, analysis.color, m, search_for(m, line.move_uci))
            tries[f"{i}:{line.move_uci}"] = try_response(
                i, sheet, await explain_moment(coach, sheet)
            )
            ready.setdefault(i, []).append(line.move_san)
    (HERE / "tries.json").write_text(json.dumps(jsonable_encoder(tries), indent=1) + "\n")

    view = review_view(analysis, result)
    view["ready_tries"] = ready  # shown as hints in the example
    data = {"game": {**game.model_dump(exclude={"pgn"}), "color": analysis.color}, "review": view}
    STATIC.write_text(json.dumps(jsonable_encoder(data), indent=2) + "\n")
    verified = [m.verified for m in result.moments]
    print(f"review: {verified} verified, summary {'yes' if result.summary else 'no'}")
    print(f"tries: {sum(t['verified'] for t in tries.values())}/{len(tries)} verified")


if __name__ == "__main__":
    load_dotenv()
    asyncio.run(build())
