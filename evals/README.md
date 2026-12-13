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

Two runs on the same 27 moments with `claude-opus-5-5`. Run 2 is the current
[results/report.md](results/report.md); run 1 is the same report at commit `824c974`.

| | Grounded, run 1 | Grounded, run 2 | Ungrounded, run 1 | Ungrounded, run 2 |
|---|---|---|---|---|
| Passed every check (quoting the game allowed) | 27/27 | 27/27 | 5/27 (19%) | 11/27 (41%) |
| Moves mentioned | 275 | 298 | 116 | 93 |
| Invented moves: legal but never graded by the engine | 0 | 0 | 10 | 2 |
| Invented moves: illegal in every position of the moment | 0 | 0 | 3 | 0 |
| Runs of moves spliced from different lines (run 2 only) | | 0 | | 0 |
| Explanations with at least one invented move | 0/27 | 0/27 | 10/27 (37%) | 2/27 (7%) |
| Verdict contradicts the engine | 0/27 | 0/27 | 12/27 (44%) | 9/27 (33%) |
| Who-stands-better contradicts the engine | 0/27 | 0/27 | 9/27 (33%) | 8/27 (30%) |

- **The grounded coach never invented a move** in either run, while mentioning roughly three
  times as many moves as the baseline. It passed on the first answer every time, so the
  retry never fired.
- **The baseline varies a lot between runs.** Its prompt was identical in both runs; the
  answers were simply sampled again. Explanations with an invented move went from 10 to 2
  of 27. The contradictions with the engine were steadier: about a third of verdicts and of
  "who stands better" in both runs.
- **What changed between runs** was the grounded prompt only (prompt version v2 to v3):
  facts for every move of every engine line instead of just the first two, and the check
  that a quoted run of moves follows one line in order. The baseline was re-sampled because
  the prompt version is part of the cache key.

## Reading five by hand

[results/hand-check.md](results/hand-check.md) shows five random moments side by side.

- **Grounded explanations matched the engine in all five, in both runs.**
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

- **Small sample, noisy baseline:** 27 moments, three players, two runs. The baseline's
  invented-move rate moved from 37% to 7% between runs, so treat any single figure as
  rough. The grounded result (0 in 54 explanations) and the contradiction rates held up.
- **The verdict comparison partly measures vocabulary.** The ungrounded model has never seen
  our definitions of Best, Good or Only move, so some disagreement is about labels, not chess.
  The invented-move counts don't have this problem.
- **The verifier is also the scorer.** By construction the grounded coach can't invent a move
  and pass. That's why the hand check matters. Prose claims ("this weakens the dark
  squares") are still unscored in both conditions; the per-move facts make them traceable,
  not automatically checked.
- **Quoting the game is credited without checking timing:** a real game move cited at the
  wrong moment isn't counted against the baseline. This favours the baseline.
