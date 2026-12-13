"""Stage 4: the model calls. One Explain call per Key moment, one Summarize call per game.

Each Explain call sees one Fact sheet and nothing else. Its answer goes through the verifier;
on failure the model gets the verifier's complaints and one more try (ADR 0002).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
from pathlib import Path
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from coach.models import (
    Classification,
    Color,
    EngineLine,
    FactSheet,
    Game,
    GameSummary,
    KeyMoment,
    LineFacts,
    MomentExplanation,
    MoveFacts,
    ReviewedMoment,
)
from coach.verify import expected_standing, feedback, mentioned_moves, verify_explanation

PROMPT_VERSION = "v4"
DEFAULT_MODEL = "claude-opus-5-5"
EFFORT = "medium"
MAX_TOKENS = 16000

T = TypeVar("T", bound=BaseModel)

_VERDICT_MEANING = {
    Classification.BLUNDER: "a blunder: it threw away a large part of your chances",
    Classification.MISTAKE: "a mistake: it gave away a clear part of your chances",
    Classification.INACCURACY: "an inaccuracy: it gave away a small part of your chances",
    Classification.ONLY_MOVE: "an only move: the single move that held the position",
    Classification.GOOD: "a playable move, below the threshold for an inaccuracy",
    Classification.BEST: "the engine's first choice",
    Classification.BRILLIANT: "a sound material sacrifice confirmed by the engine",
}

EXPLAIN_SYSTEM = """\
You are a chess coach. A chess engine has already analysed the game. Your job is to explain \
its findings to the player in plain language. You never judge positions yourself.

Rules:
1. Ground every statement in the fact sheet. Moves, lines, numbers and tactical facts come \
only from it. If the fact sheet doesn't support a claim, leave the claim out. Say that a piece \
attacks, defends or guards something only when a note in the fact sheet says so. A material \
balance applies only at the point the fact sheet gives it for: after the opponent's reply, or \
at the end of a line. When a line stops in the middle of an exchange, don't present its \
material as the final result. Notes describe the moves of each line, not every move \
available: never say a side has no checks or captures, or that a reply is forced, unless the \
fact sheet says so.
2. Mention only moves listed under ALLOWED MOVES, and write every move in backticks, like \
`Nxe5`. Name squares and pieces in plain words ("the knight on f3"), never in backticks. \
When you quote several moves in a row, they must follow one engine line in its exact order.
3. verdict must be exactly the engine verdict in the fact sheet, and standing_after exactly \
the standing it gives.
4. Explain why, using the engine lines: what the opponent's best reply does after the move \
played, and what the engine's choice achieves instead. For an only move, explain what the \
alternatives would have allowed. When the player found the best move, explain what \
it achieves and use a lower-ranked line for comparison. Never invent an error. \
Engine continuations are hypothetical. Do not imply they were played in the game.
5. Speak to the player as "you". Match the depth to their rating: below 1200, name the basic \
idea (a loose piece, a missed capture); above 2000, talk in concrete lines and plans.
6. Be brief. headline: under 10 words. what_happened: 1-2 sentences. why_it_matters: 2-3 \
sentences. lesson: one sentence that applies to future games, not just this position.
7. Mention a win chance at most once. Mention the clock only if it was low.\
"""

SUMMARY_SYSTEM = """\
You are a chess coach finishing a game review. You get the checked explanations of the \
game's key moments, and nothing else.

Write:
- summary: two sentences telling the story of the game for the player, addressed as "you".
- study_suggestions: one or two concrete things to practise, each tied to the key moments it \
comes from by move number.

Use only what the explanations say. Describe ideas, not moves: write no chess moves at all.\
"""

UNGROUNDED_SYSTEM = """\
You are a chess coach. Explain the given move from the player's game in plain language: \
what happened, why it mattered, and the lesson. Write every move in backticks, like `Nxe5`, \
and name squares and pieces in plain words ("the knight on f3"), never in backticks. \
Speak to the player as "you". Be brief: headline under 10 words, what_happened 1-2 sentences, \
why_it_matters 2-3 sentences, lesson one sentence.\
"""

ENGINE_ONLY_SYSTEM = (
    UNGROUNDED_SYSTEM
    + " A chess engine has analysed the move: verdict and standing_after must be exactly the "
    "ones its analysis gives."
)


# ---------------------------------------------------------------- rendering the fact sheet


def _time_control(tc: str, time_class: str) -> str:
    if tc == "-":  # a game played without a clock
        return f"untimed ({time_class})"
    if "/" in tc:  # daily: "1/86400"
        days = int(tc.split("/")[1]) // 86400
        return f"daily, {days} day{'s' if days != 1 else ''} per move"
    base, _, inc = tc.partition("+")
    minutes = int(base) / 60
    text = f"{minutes:g} min"
    if inc and inc != "0":
        text += f" + {inc} s per move"
    return f"{text} ({time_class})"


def _clock(seconds: float | None) -> str | None:
    if seconds is None:
        return None
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


def _material(diff: int, name: str) -> str:
    if diff == 0:
        return "level"
    word = "pawn" if abs(diff) == 1 else "pawns"
    return f"{name} {'up' if diff > 0 else 'down'} {abs(diff)} {word} of material"


def move_labels(moment: KeyMoment, line: EngineLine) -> list[str]:
    """Each move with its number: ['18. Nce2', '18... exf5', '19. exf5', ...]."""
    number = moment.move_number
    labels: list[str] = []
    white_to_move = moment.color == Color.WHITE
    for san in line.pv_san:
        labels.append(f"{number}. {san}" if white_to_move else f"{number}... {san}")
        if not white_to_move:
            number += 1
        white_to_move = not white_to_move
    return labels


def numbered_line(moment: KeyMoment, line: EngineLine) -> str:
    """`18. Nce2 exf5 19. exf5 Ne5` with correct move numbers for either side."""
    labels = move_labels(moment, line)
    # after the first move, Black's moves drop their "12..." prefix
    rest = [label.split(" ", 1)[1] if "..." in label else label for label in labels[1:]]
    return " ".join(labels[:1] + rest)


def _move_note(f: MoveFacts) -> str | None:
    notes = []
    if f.is_mate:
        notes.append("checkmate")
    elif f.is_check:
        notes.append("check")
    if f.captured:
        notes.append(f"captures {f.captured}")
    if f.threatens:
        notes.append("attacks " + ", ".join(f.threatens))
    if f.defends:
        notes.append("defends pieces under attack: " + ", ".join(f.defends))
    return "; ".join(notes) if notes else None


def _line_block(m: KeyMoment, me: str, title: str, line: EngineLine, facts: LineFacts) -> list[str]:
    """One engine line, then a note for every move in it that checks, captures, threatens or
    defends."""
    material = _material(facts.material_end, me)
    if facts.open_capture:
        material += f" (the line stops mid-exchange: {facts.open_capture})"
    out = [
        f"- {title}: `{numbered_line(m, line)}` -> win chance {line.win_pct:.0f}%; "
        f"material at the end of the line: {material}"
    ]
    notes = [
        f"    - `{label}`: {note}"
        for label, f in zip(move_labels(m, line), facts.moves, strict=True)
        if (note := _move_note(f))
    ]
    return out + (
        notes or ["    - none of this line's moves checks, captures, threatens or defends"]
    )


def _subject(sheet: FactSheet) -> list[str]:
    """Which move the sheet is about. A Tried move is marked so it's never mistaken for the game."""
    m, game = sheet.moment, sheet.played_in_game
    if game is None:
        return [f"- Move played: `{m.played.move_san}`"]
    verdict = sheet.played_in_game_classification
    return [
        f"- Move tried: `{m.played.move_san}`. {sheet.reviewed_player} is exploring this move on "
        "the board; it was NOT played in the game. Explain the tried move.",
        f"- For comparison, the move played in the game was `{game.move_san}` "
        f"({verdict.value if verdict else 'unclassified'}, win chance {game.win_pct:.0f}%)",
    ]


def render_fact_sheet(sheet: FactSheet) -> str:
    m = sheet.moment
    me = sheet.reviewed_player
    side = "White" if sheet.color == Color.WHITE else "Black"
    rating = f", rated {sheet.player_rating}" if sheet.player_rating else ""
    opp_rating = f", rated {sheet.opponent_rating}" if sheet.opponent_rating else ""
    to_move = f"{m.move_number}{'.' if sheet.color == Color.WHITE else '...'}"

    out = [
        "GAME",
        f"- Reviewed player: {me} ({side}{rating})",
        f"- Opponent: {sheet.opponent}{opp_rating}",
        f"- Time control: {_time_control(sheet.time_control, sheet.time_class)}",
    ]
    if sheet.opening:
        out.append(f"- Opening: {sheet.opening}")
    out += [
        f"- Result: {me} {sheet.reviewed_player_outcome} ({sheet.result})",
        "",
        f"KEY MOMENT: move {to_move} ({side} to move)",
        f"- Position (FEN): {m.fen_before}",
        *_subject(sheet),
        f"- Engine verdict: {m.classification.value} ({_VERDICT_MEANING[m.classification]})",
        f"- Win chance for {me}: {m.win_before:.0f}% before the move, {m.win_after:.0f}% after"
        + (f" ({m.win_loss:.0f} points lost)" if m.win_loss >= 1 else ""),
        f"- Standing after the move: {expected_standing(m.win_after).value}",
        f"- Material before the move: {_material(sheet.material_before, me)}",
        "- Material right after the move and the opponent's best reply (before any recapture): "
        + _material(sheet.material_after_line, me),
    ]
    if clock := _clock(m.clock_seconds):
        out.append(f"- {me}'s clock after the move: {clock}")
    if m.classification == Classification.ONLY_MOVE and len(m.best_lines) >= 2:
        out.append(
            f"- The next best move, `{m.best_lines[1].move_san}`, would have left a "
            f"{m.best_lines[1].win_pct:.0f}% win chance"
        )

    out += [
        "",
        "ENGINE LINES (each starts with the candidate move, then best play by both sides; "
        "the notes under a line are computed facts about its moves)",
    ]
    tried = sheet.played_in_game is not None
    if all(line.move_uci != m.played.move_uci for line in m.best_lines):
        title = "Move tried (not played in the game)" if tried else "Move played"
        out += _line_block(m, me, title, m.played, sheet.played_facts)
    for rank, (line, facts) in enumerate(zip(m.best_lines, sheet.best_facts, strict=True), 1):
        same = " (the move played)" if line.move_uci == m.played.move_uci else ""
        same = " (the move tried)" if same and tried else same
        if tried and line.move_uci == sheet.played_in_game.move_uci:
            same = " (the move played in the game)"
        out += _line_block(m, me, f"Engine choice {rank}{same}", line, facts)
    if tried and sheet.played_in_game_facts:
        game = sheet.played_in_game
        if all(line.move_uci != game.move_uci for line in m.best_lines):
            out += _line_block(m, me, "Move played in the game", game, sheet.played_in_game_facts)

    out += ["", f"PIECES LEFT IN DANGER BY THE MOVE {'TRIED' if tried else 'PLAYED'}"]
    if sheet.pieces_in_danger:
        for p in sheet.pieces_in_danger:
            out.append(f"- {p.piece} on {p.square}, attacked by {', '.join(p.attackers)}")
    else:
        out.append("- none")

    out += [
        "",
        "ALLOWED MOVES (the only moves you may mention; a run of several moves must follow "
        "one line above in order)",
    ]
    out.append(", ".join(f"`{s}`" for s in sheet.allowed_moves))
    return "\n".join(out)


def ungrounded_prompt(game: Game, moment: KeyMoment, username: str) -> str:
    """Baseline for the evaluation: the game's moves and the move number, no engine facts."""
    side = "White" if moment.color == Color.WHITE else "Black"
    moves = game.pgn.split("\n\n", 1)[-1]
    return (
        f"Game (PGN moves):\n{moves}\n\n"
        f"I am {username}, playing {side}. Explain my move {moment.move_number}"
        f"{'.' if moment.color == Color.WHITE else '...'}{moment.played.move_san}."
    )


def engine_only_prompt(game: Game, sheet: FactSheet, username: str) -> str:
    """Middle condition for the evaluation: the baseline prompt plus the engine's verdict, win
    chances and best line, without the Fact sheet's per-move facts or closed list of moves."""
    m = sheet.moment
    best = m.best_lines[0]
    return (
        ungrounded_prompt(game, m, username) + "\n\nEngine analysis of this move:\n"
        f"- Verdict: {m.classification.value} ({_VERDICT_MEANING[m.classification]})\n"
        f"- My win chance: {m.win_before:.0f}% before the move, {m.win_after:.0f}% after\n"
        f"- Standing after the move: {expected_standing(m.win_after).value}\n"
        f"- After my move, best play continues: `{numbered_line(m, m.played)}`\n"
        f"- The engine's best move instead: `{numbered_line(m, best)}` "
        f"(win chance {best.win_pct:.0f}%)"
    )


# ---------------------------------------------------------------- model client with cache


class CoachModel:
    """Thin wrapper over the Anthropic client: structured output, refusal handling, disk cache."""

    def __init__(
        self,
        client: anthropic.AsyncAnthropic | None = None,
        model: str | None = None,
        cache_dir: Path | None = None,
        use_cache: bool = True,
    ):
        self.client = client or anthropic.AsyncAnthropic()
        self.model = model or os.environ.get("COACH_MODEL") or DEFAULT_MODEL
        self.cache_dir = cache_dir or Path(os.environ.get("COACH_CACHE_DIR", ".cache")) / "llm"
        self.use_cache = use_cache

    def _key(self, system: str, messages: list[dict], output_type: type[BaseModel]) -> str:
        blob = json.dumps(
            {
                "prompt_version": PROMPT_VERSION,
                "model": self.model,
                "system": system,
                "messages": messages,
                "schema": output_type.model_json_schema(),
            },
            sort_keys=True,
        )
        return hashlib.sha256(blob.encode()).hexdigest()[:24]

    async def ask(self, system: str, messages: list[dict], output_type: type[T]) -> T | None:
        """One structured call. None when the model refuses or returns nothing usable."""
        path = self.cache_dir / f"{self._key(system, messages, output_type)}.json"
        if self.use_cache and path.exists():
            return output_type.model_validate_json(path.read_text())

        response = await self.client.beta.messages.parse(
            model=self.model,
            max_tokens=MAX_TOKENS,
            system=system,
            messages=messages,
            output_format=output_type,
            output_config={"effort": EFFORT},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        if response.stop_reason in ("refusal", "max_tokens") or response.parsed_output is None:
            return None
        result: T = response.parsed_output
        if self.use_cache:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(result.model_dump_json(indent=1))
        return result


# ---------------------------------------------------------------- pipeline steps


async def explain_moment(coach: CoachModel, sheet: FactSheet) -> ReviewedMoment:
    """Explain, verify, and on failure retry once with the verifier's complaints."""
    messages: list[dict] = [{"role": "user", "content": render_fact_sheet(sheet)}]
    explanation = verification = None
    attempts = 0
    while attempts < 2:
        attempts += 1
        explanation = await coach.ask(EXPLAIN_SYSTEM, messages, MomentExplanation)
        if explanation is None:
            break
        verification = verify_explanation(explanation, sheet)
        if verification.ok:
            break
        messages = messages + [
            {"role": "assistant", "content": explanation.model_dump_json()},
            {"role": "user", "content": feedback(verification)},
        ]
    return ReviewedMoment(
        fact_sheet=sheet,
        explanation=explanation,
        verification=verification,
        attempts=attempts,
        verified=bool(verification and verification.ok),
    )


async def explain_ungrounded(
    coach: CoachModel, game: Game, sheet: FactSheet, username: str, engine: bool = False
) -> ReviewedMoment:
    """Evaluation baseline: no Fact sheet, no retry. Verified against the same Fact sheet. With
    `engine`, the prompt also carries the engine's verdict, win chances and best line."""
    if engine:
        system, prompt = ENGINE_ONLY_SYSTEM, engine_only_prompt(game, sheet, username)
    else:
        system, prompt = UNGROUNDED_SYSTEM, ungrounded_prompt(game, sheet.moment, username)
    explanation = await coach.ask(system, [{"role": "user", "content": prompt}], MomentExplanation)
    verification = verify_explanation(explanation, sheet) if explanation else None
    return ReviewedMoment(
        fact_sheet=sheet,
        explanation=explanation,
        verification=verification,
        attempts=1,
        verified=bool(verification and verification.ok),
    )


def _summary_input(moments: list[ReviewedMoment]) -> str:
    blocks = []
    for rm in moments:
        e, m = rm.explanation, rm.fact_sheet.moment
        assert e is not None
        blocks.append(
            f"MOVE {m.move_number} ({e.verdict.value})\n"
            f"{e.headline}\n{e.what_happened}\n{e.why_it_matters}\nLesson: {e.lesson}"
        )
    sheet = moments[0].fact_sheet
    header = (
        f"Player: {sheet.reviewed_player}, rated {sheet.player_rating}, "
        f"{sheet.reviewed_player_outcome} this game.\n\n"
    )
    return header + "\n\n".join(blocks)


async def summarize(coach: CoachModel, moments: list[ReviewedMoment]) -> GameSummary | None:
    """Summary and Study suggestions, built only from verified explanations."""
    verified = [rm for rm in moments if rm.verified]
    if not verified:
        return None
    messages: list[dict] = [{"role": "user", "content": _summary_input(verified)}]
    for _ in (1, 2):
        summary = await coach.ask(SUMMARY_SYSTEM, messages, GameSummary)
        if summary is None:
            return None
        text = (
            summary.summary
            + "\n"
            + "\n".join(s.title + " " + s.why for s in summary.study_suggestions)
        )
        if not mentioned_moves(text):  # the summary may name no moves at all
            return summary
        messages = messages + [
            {"role": "assistant", "content": summary.model_dump_json()},
            {"role": "user", "content": "Write no chess moves at all. Rewrite the summary."},
        ]
    return None  # dropped rather than shown unchecked


async def explain_all(coach: CoachModel, sheets: list[FactSheet]) -> list[ReviewedMoment]:
    return list(await asyncio.gather(*(explain_moment(coach, s) for s in sheets)))
