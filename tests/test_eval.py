from coach.explain import engine_only_prompt
from coach.models import Classification, MomentExplanation, Standing
from evals.run_eval import _record, render_report


def _e(text, verdict=Classification.BLUNDER, standing=Standing.OPPONENT):
    return MomentExplanation(
        headline="h",
        what_happened=text,
        why_it_matters="",
        lesson="",
        verdict=verdict,
        standing_after=standing,
    )


def test_record_counts_each_kind_of_problem(trap_sheet):
    clean = _record("grounded_final", "~1000", trap_sheet, _e("`Nxf7` allowed `Qxg2`."), [])
    assert clean["passed"] and clean["moves_mentioned"] == 2
    bad = _record(
        "ungrounded",
        "~1000",
        trap_sheet,
        _e("`d3` or `Qa4`.", verdict=Classification.MISTAKE),
        set(),
    )
    assert (bad["unlisted"], bad["illegal"], bad["wrong_verdict"]) == (1, 1, 1)
    assert _record("ungrounded", "~1000", trap_sheet, None, [])["answered"] is False


def test_report_table(trap_sheet):
    records = [
        _record("grounded_final", "~1000", trap_sheet, _e("`Nxf7` allowed `Qxg2`."), []),
        _record("grounded_first", "~1000", trap_sheet, _e("`d3`."), []),
        _record("engine_only", "~1000", trap_sheet, _e("`Bxf7+` was better."), []),
        _record("ungrounded", "~1000", trap_sheet, _e("`Qa4`."), []),
    ]
    report = render_report(records, "test-model")
    row = (
        "| Passed the app's own check (Fact sheet moves only) | 1/1 (100%) | 0/1 (0%) | 1/1 (100%)"
    )
    assert row + " | 0/1 (0%) |" in report
    row = "| Explanations with an invented move | 0/1 (0%) | 1/1 (100%) | 0/1 (0%)"
    assert row + " | 1/1 (100%) |" in report


def test_engine_only_prompt_has_the_engine_results_but_no_fact_sheet(trap_game, trap_sheet):
    prompt = engine_only_prompt(trap_game, trap_sheet, "trapped")
    assert "- Verdict: blunder" in prompt and "55% before the move, 5% after" in prompt
    assert "`5. Nxf7 Qxg2 6. Rf1 Qxe4+`" in prompt and "`5. Bxf7+ Ke7 6. O-O`" in prompt
    assert "ALLOWED MOVES" not in prompt and "attacks" not in prompt


def test_moves_played_in_the_game_are_not_invented(trap_sheet):
    r = _record("ungrounded", "~1000", trap_sheet, _e("Earlier, `d3` was possible."), ["d3"])
    assert r["quoted_game_moves"] == 1 and r["unlisted"] == 0
    assert r["passed_allowing_game_moves"] and not r["passed"]


def test_runs_from_the_actual_game_are_not_mixed_lines(trap_sheet):
    text = "Earlier `Bxf7+ Qxg2` happened."  # spliced across engine lines
    spliced = _record("ungrounded", "~1000", trap_sheet, _e(text), [])
    assert spliced["wrong_line"] == 1 and not spliced["passed_allowing_game_moves"]
    quoted = _record("ungrounded", "~1000", trap_sheet, _e(text), ["e4", "Bxf7", "Qxg2"])
    assert quoted["wrong_line"] == 0 and quoted["quoted_game_moves"] == 1
