# Evaluation

Does grounding the coach in engine facts stop it from making things up? This compares two
ways of explaining the same Key moments, scored by the same verifier.

```sh
uv run python -m evals.run_eval run      # needs ANTHROPIC_API_KEY and Stockfish on PATH
```

Model answers are cached under `.cache/llm`, so re-running re-scores without new calls.
`select` re-picks games from Chess.com; the committed [games.json](games.json) keeps the
run reproducible.

## Setup

- **Games:** 9 recent games, 3 each from three public players whose rapid ratings were about
  1100, 1550 and 2200, sampled from a public Chess.com club. 27 Key moments in total.
- **Grounded:** the app's own path. The prompt is the rendered **Fact sheet**, and the
  verifier's one retry is allowed. Scored on the first answer and on the final one.
- **Ungrounded:** the game's full move list, the player's colour and the move number. Same
  model, same output schema, same rules about backticks. No retry.
- **Scoring:** every move an explanation mentions is checked against that moment's Fact sheet.
  A move outside it is **invented** unless it was actually played in the game: the ungrounded
  prompt has the whole game, so quoting it is fair. Verdict and standing are compared with
  the engine's.

## Results

Three runs on the same 27 moments with `claude-opus-5-5`. Run 3 is the current
[results/report.md](results/report.md); runs 1 and 2 are the same report at commits `824c974`
and `9065078`.

| | Grounded, run 1 | run 2 | run 3 | Ungrounded, run 1 | run 2 | run 3 |
|---|---|---|---|---|---|---|
| Passed every check (quoting the game allowed) | 27/27 | 27/27 | 27/27 | 5/27 (19%) | 11/27 (41%) | 7/27 (26%) |
| Moves mentioned | 275 | 298 | 322 | 116 | 93 | 113 |
| Invented moves: legal but never graded by the engine | 0 | 0 | 0 | 10 | 2 | 15 |
| Invented moves: illegal in every position of the moment | 0 | 0 | 0 | 3 | 0 | 2 |
| Runs of moves spliced from different lines (runs 2 and 3) | | 0 | 0 | | 0 | 0 |
| Explanations with at least one invented move | 0/27 | 0/27 | 0/27 | 10/27 (37%) | 2/27 (7%) | 12/27 (44%) |
| Verdict contradicts the engine | 0/27 | 0/27 | 0/27 | 12/27 (44%) | 9/27 (33%) | 12/27 (44%) |
| Who-stands-better contradicts the engine | 0/27 | 0/27 | 0/27 | 9/27 (33%) | 8/27 (30%) | 7/27 (26%) |

- **The grounded coach never invented a move** in any run, while mentioning about three
  times as many moves as the baseline. It passed on the first answer every time, so the
  retry never fired.
- **The baseline varies a lot between runs.** Its prompt was identical in all three runs; the
  answers were simply sampled again. Explanations with an invented move went from 10 to 2
  to 12 of 27. The contradictions with the engine were steadier: roughly a third of verdicts
  and of "who stands better" in every run.
- **What changed between runs** was the grounded prompt only. v2 to v3: facts for every move
  of every engine line instead of just the first two, and the check that a quoted run of
  moves follows one line in order. v3 to v4: the material at the end of every line, marked
  when the line stops in the middle of an exchange, which of the player's attacked pieces a
  move defends, and rules that the coach may say a piece attacks or guards something only
  when a note says so, and may not claim a side has no checks or that a reply is forced. The
  baseline was re-sampled from v2 to v3 because the prompt version is part of the cache key.
  v4 was revised once during review without changing its label, so run 3's baseline is
  reused unchanged and only the grounded answers were asked again.
- **Why v4:** a review of v3's output found prose that passed every check but was wrong. The
  coach applied the material balance after the first reply to the end of a longer line
  ("you end up a pawn down" where the line ends level), counted material in the middle of an
  exchange, read "no checks in this line" as "no checks available", and in the example
  review said a bishop on e4 guards a pawn on h3, which it can't. The verifier checks moves,
  not prose, so none of these was caught.

## Reading five by hand

[results/hand-check.md](results/hand-check.md) shows five random moments side by side.

- **Grounded explanations matched the engine in all five, in every run.** In run 3 I checked
  each concrete claim in the five against its Fact sheet and the board. Every material count
  ("you finish up 2 pawns", "leaves you down 3 pawns") and every attack and defence
  ("`e4` Black's pawn also attacks your knight on f3", "`Nc2`, which also defends b4") has a
  matching note. Two claims have no note behind them, though both are true on the board:
  "`Bg4` ... pinning the knight on f3" (pins aren't computed) and, after `Bb7`, "your bishop
  is already safe". The rule against unsupported tactical claims is followed well but not
  perfectly. Phrases such as "your stranded bishop" are
  interpretation, not facts.
- **Run 2's prose claims now trace to computed facts.** In run 1 the coach wrote "`Nf2+`
  forks your king and pieces", which was true (I checked it on the board) but not stated
  anywhere in the Fact sheet. In run 2 it wrote "`Nf2+` forks your king and your queen on
  d1", and the Fact sheet says "`17... Nf2+`: check; attacks White's queen on d1". The same
  holds for "after `Rxd8` Black's rook immediately hits your bishop on a8" and "`Rb3` goes
  after the pawn on b6".
- **Ungrounded explanations read well and are often right about the idea,** but they say
  things the engine never considered (run 1: "Black's `Bd7` reply hits your queen and
  rook"), disagree with the engine's verdict, and use hindsight, justifying a move by what
  happened ten moves later.

## Caveats

- **Small sample, noisy baseline:** 27 moments, three players, three runs. The baseline's
  invented-move rate moved between 7% and 44%, so treat any single figure as rough. The
  grounded result (0 in 81 explanations) and the contradiction rates held up.
- **The verdict comparison partly measures vocabulary.** The ungrounded model has never seen
  our definitions of Best, Good or Only move, so some disagreement is about labels, not chess.
  The invented-move counts don't have this problem.
- **The verifier is also the scorer.** By construction the grounded coach can't invent a move
  and pass, and it is told the verdict and standing, so those rows are nearly guaranteed for
  it. The meaningful comparison is the invented-move count; the hand check covers the prose. Prose claims ("this weakens the dark
  squares") are still unscored in both conditions; the per-move facts make them traceable,
  not automatically checked.
- **Quoting the game is credited without checking timing:** a real game move cited at the
  wrong moment isn't counted against the baseline. This favours the baseline.
