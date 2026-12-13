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

From [results/report.md](results/report.md), model `claude-opus-5-5`:

| | Grounded (shipped) | Ungrounded |
|---|---|---|
| Passed every check (quoting the game allowed) | 27/27 | 5/27 (19%) |
| Moves mentioned | 275 | 116 |
| Invented moves: legal but never graded by the engine | 0 | 10 |
| Invented moves: illegal in every position of the moment | 0 | 3 |
| Explanations with at least one invented move | 0/27 | 10/27 (37%) |
| Verdict contradicts the engine | 0/27 | 12/27 (44%) |
| Who-stands-better contradicts the engine | 0/27 | 9/27 (33%) |

The grounded coach mentioned more than twice as many moves and invented none. It passed on
the first answer every time, so the retry never fired in this sample.

## Reading five by hand

[results/hand-check.md](results/hand-check.md) shows five random moments side by side.

- **Grounded explanations matched the engine in all five.** Their tactical claims came from
  the lines. One claim the verifier can't check, "`Nf2+` forks your king and pieces", I
  checked on the board: the knight does attack the king on h1, the queen on d1 and the
  bishop on d3.
- **Ungrounded explanations read well and were often right about the idea**, but invented
  specifics: "Black's `Bd7` reply hits your queen and rook" in a line the engine never
  considered, and an "only move" verdict where the engine had several good options.
- **The baseline uses hindsight.** One ungrounded explanation justified a move by what
  happened ten moves later ("that is exactly how `Bxd1` won White's queen"). True of this
  game, but not something the player could have known at the time.

## Caveats

- **Small sample:** 27 moments, three players, one run per moment. The direction is clear;
  the exact percentages are not.
- **The verdict comparison partly measures vocabulary.** The ungrounded model has never seen
  our definitions of Best, Good or Only move, so some disagreement is about labels, not chess.
  The invented-move counts don't have this problem.
- **The verifier is also the scorer.** By construction the grounded coach can't invent a move
  and pass. That's why the hand check matters. It also means prose claims ("this weakens the
  dark squares") are unscored in both conditions.
- **Quoting the game is credited without checking timing:** a real game move cited at the
  wrong moment isn't counted against the baseline. This favours the baseline.
