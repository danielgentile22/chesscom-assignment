import asyncio
from types import SimpleNamespace

from coach.explain import CoachModel, explain_moment, numbered_line, render_fact_sheet, summarize
from coach.models import (
    Classification,
    Color,
    GameSummary,
    MomentExplanation,
    Standing,
    StudySuggestion,
)


class FakeClient:
    """Stands in for AsyncAnthropic: returns scripted parsed outputs and records each request."""

    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))

    async def _parse(self, **kwargs):
        self.requests.append(kwargs)
        out = self.outputs.pop(0)
        if out == "refusal":
            return SimpleNamespace(stop_reason="refusal", parsed_output=None)
        return SimpleNamespace(stop_reason="end_turn", parsed_output=out)


def _coach(outputs, tmp_path):
    client = FakeClient(outputs)
    return CoachModel(client=client, model="test-model", cache_dir=tmp_path), client


def _explanation(text, verdict=Classification.BLUNDER, standing=Standing.OPPONENT):
    return MomentExplanation(
        headline="Grabbed a poisoned pawn",
        what_happened=text,
        why_it_matters="",
        lesson="Check what your opponent threatens.",
        verdict=verdict,
        standing_after=standing,
    )


GOOD = _explanation("`Nxf7` let `Qxg2` in; `Bxf7+` was the engine's choice.")
BAD = _explanation("You should have played `d3`.")


def test_fact_sheet_render_contains_engine_facts(trap_sheet):
    text = render_fact_sheet(trap_sheet)
    assert "Engine verdict: blunder" in text
    assert "55% before the move, 5% after" in text
    assert "`5. Bxf7+ Ke7 6. O-O`" in text
    assert "clock after the move: 5:12" in text
    assert text.rstrip().endswith("`Nxf7`, `Qxg2`, `Rf1`, `Qxe4+`, `Bxf7+`, `Ke7`, `O-O`")


def test_numbered_line_for_black(trap_sheet):
    moment = trap_sheet.moment.model_copy(update={"color": Color.BLACK, "move_number": 12})
    assert numbered_line(moment, moment.best_lines[0]) == "12... Bxf7+ 13. Ke7 O-O"


def test_clean_first_answer_is_verified(trap_sheet, tmp_path):
    coach, client = _coach([GOOD], tmp_path)
    rm = asyncio.run(explain_moment(coach, trap_sheet))
    assert rm.verified and rm.attempts == 1 and len(client.requests) == 1
    assert client.requests[0]["fallbacks"] == "default"


def test_failed_check_retries_with_the_verifiers_complaint(trap_sheet, tmp_path):
    coach, client = _coach([BAD, GOOD], tmp_path)
    rm = asyncio.run(explain_moment(coach, trap_sheet))
    assert rm.verified and rm.attempts == 2
    retry = client.requests[1]["messages"]
    assert retry[-1]["role"] == "user" and "`d3` is not in the fact sheet" in retry[-1]["content"]


def test_two_failures_leave_an_unverified_explanation(trap_sheet, tmp_path):
    coach, _ = _coach([BAD, BAD], tmp_path)
    rm = asyncio.run(explain_moment(coach, trap_sheet))
    assert not rm.verified and rm.attempts == 2 and rm.explanation is not None


def test_refusal_gives_no_explanation(trap_sheet, tmp_path):
    coach, _ = _coach(["refusal"], tmp_path)
    rm = asyncio.run(explain_moment(coach, trap_sheet))
    assert rm.explanation is None and not rm.verified


def test_answers_are_cached(trap_sheet, tmp_path):
    coach, client = _coach([GOOD], tmp_path)
    asyncio.run(explain_moment(coach, trap_sheet))
    asyncio.run(explain_moment(coach, trap_sheet))  # would pop an empty list if not cached
    assert len(client.requests) == 1


def test_summary_uses_only_verified_moments_and_rejects_moves(trap_sheet, tmp_path):
    with_moves = GameSummary(summary="After `Qxg2` it was over.", study_suggestions=[])
    clean = GameSummary(
        summary="You grabbed material and got mated.",
        study_suggestions=[
            StudySuggestion(title="Checks, captures, threats", why="...", moment_move_numbers=[5])
        ],
    )
    coach, client = _coach([GOOD, with_moves, clean], tmp_path)
    rm = asyncio.run(explain_moment(coach, trap_sheet))
    summary = asyncio.run(summarize(coach, [rm]))
    assert summary == clean and len(client.requests) == 3

    coach, client = _coach([BAD, BAD], tmp_path / "other")
    unverified = asyncio.run(explain_moment(coach, trap_sheet))
    assert asyncio.run(summarize(coach, [unverified])) is None


def test_fact_sheet_render_has_a_note_for_every_tactical_move(trap_sheet):
    text = render_fact_sheet(trap_sheet)
    assert "    - `5. Nxf7`: captures Black's pawn on f7" in text
    assert "    - `5... Qxg2`: captures White's pawn on g2" in text
    assert "    - `6... Qxe4+`: check; captures White's pawn on e4" in text
