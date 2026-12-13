"""The whole pipeline for one game: fetch, analyze, facts, explain and verify, summarize."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

from coach.analyze import analyze_game
from coach.explain import PROMPT_VERSION, CoachModel, explain_all, summarize
from coach.facts import build_fact_sheets
from coach.fetch import find_game
from coach.models import Game, GameAnalysis, VerifiedReview

# (stage, fraction of that stage done)
Progress = Callable[[str, float], None]


async def review_game(
    game: Game,
    username: str,
    coach: CoachModel | None = None,
    progress: Progress | None = None,
    analysis: GameAnalysis | None = None,
) -> VerifiedReview:
    report = progress or (lambda _stage, _f: None)
    coach = coach or CoachModel()

    if analysis is None:
        report("analyzing", 0.0)
        analysis = await asyncio.to_thread(
            analyze_game, game, username, progress=lambda f: report("analyzing", f)
        )
    sheets = build_fact_sheets(game, analysis)

    report("explaining", 0.0)
    moments = await explain_all(coach, sheets)
    report("summarizing", 0.0)
    summary = await summarize(coach, moments)
    report("done", 1.0)

    return VerifiedReview(
        game=game,
        analysis=analysis,
        username=username,
        color=analysis.color,
        moments=moments,
        summary=summary,
        model=coach.model,
        prompt_version=PROMPT_VERSION,
    )


async def review_by_id(
    username: str, game_id: str, coach: CoachModel | None = None, progress: Progress | None = None
) -> VerifiedReview:
    (progress or (lambda _s, _f: None))("fetching", 0.0)
    game = await find_game(username, game_id)
    return await review_game(game, username, coach, progress)
