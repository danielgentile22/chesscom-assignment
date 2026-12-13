from coach.models import Classification, IssueKind, MomentExplanation, Standing
from coach.verify import (
    expected_standing,
    follows_a_line,
    mentioned_moves,
    mentioned_runs,
    normalize,
    verify_explanation,
)


def test_normalize():
    assert normalize("18...Nxe5+!") == "Nxe5"
    assert normalize("5. Bxf7#") == "Bxf7"
    assert normalize("0-0") == "O-O"
    assert normalize("0-0-0") == "O-O-O"


def test_moves_in_backticks_including_numbered_lines():
    text = "Instead of `Nxf7`, play `5. Bxf7+ Ke7 6. O-O`."
    assert mentioned_moves(text) == ["Nxf7", "Bxf7", "Ke7", "O-O"]


def test_squares_in_prose_are_not_moves_but_bare_piece_moves_are():
    text = "The pawn on e5 fell, and after Qxg2 the rook on h1 hangs. Castling 0-0 was better."
    assert mentioned_moves(text) == ["Qxg2", "O-O"]


def _explanation(text="", verdict=Classification.BLUNDER, standing=Standing.OPPONENT):
    return MomentExplanation(
        headline="h",
        what_happened=text,
        why_it_matters="",
        lesson="",
        verdict=verdict,
        standing_after=standing,
    )


def test_clean_explanation_passes(trap_sheet):
    v = verify_explanation(_explanation("`Nxf7` lets `Qxg2` in; `Bxf7+` was right."), trap_sheet)
    assert v.ok and v.moves_checked == ["Nxf7", "Qxg2", "Bxf7"]


def test_unlisted_and_illegal_moves_are_told_apart(trap_sheet):
    # d3 is legal at the root but the engine never graded it; Qh5 is illegal everywhere here
    v = verify_explanation(_explanation("Better was `d3`, or `Qa4`."), trap_sheet)
    kinds = {i.move: i.kind for i in v.issues}
    assert kinds == {"d3": IssueKind.UNLISTED_MOVE, "Qa4": IssueKind.ILLEGAL_MOVE}


def test_verdict_and_standing_must_match_engine(trap_sheet):
    v = verify_explanation(
        _explanation(verdict=Classification.MISTAKE, standing=Standing.BALANCED), trap_sheet
    )
    assert {i.kind for i in v.issues} == {IssueKind.WRONG_VERDICT, IssueKind.WRONG_STANDING}


def test_expected_standing_bands():
    assert expected_standing(75) == Standing.REVIEWED_PLAYER
    assert expected_standing(50) == Standing.BALANCED
    assert expected_standing(20) == Standing.OPPONENT


def test_runs_of_moves():
    text = "After `Nxf7 Qxg2` and `Rf1` `Qxe4+`, compare `Bxf7+`, `Ke7`."
    assert mentioned_runs(text) == [["Nxf7", "Qxg2"], ["Rf1", "Qxe4"]]
    # explanation fields are joined by new lines; a move ending one field doesn't run on
    assert mentioned_runs("Why `Nxf7`\n`Qxg2` wins") == []


def test_a_run_must_follow_one_line_in_order():
    lines = [["Nxf7", "Qxg2", "Rf1", "Qxe4+"], ["Bxf7+", "Ke7", "O-O"]]
    assert follows_a_line(["Qxg2", "Rf1"], lines)
    assert not follows_a_line(["Rf1", "Qxg2"], lines)  # wrong order
    assert not follows_a_line(["Nxf7", "Rf1"], lines)  # skips a move
    assert not follows_a_line(["Qxg2", "Ke7"], lines)  # mixes two lines


def test_moves_mixed_across_lines_are_flagged(trap_sheet):
    # every move is in the fact sheet, but the run splices the two lines together
    v = verify_explanation(_explanation("Then `Bxf7+ Qxg2 O-O` follows."), trap_sheet)
    assert [i.kind for i in v.issues] == [IssueKind.WRONG_LINE]
    ok = verify_explanation(_explanation("Then `Bxf7+ Ke7 O-O` follows."), trap_sheet)
    assert ok.ok
