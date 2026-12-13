# Chess coach

A local desktop Game review app for the Chess.com AI/ML internship, Track B.
Replay every move of a recent game, explore alternatives and get coaching on
up to three Key moments.

## Run the web app

With [uv](https://docs.astral.sh/uv/) installed, run this from the project root.

```sh
uv run uvicorn coach.app:app
```

Open [localhost:8000](http://localhost:8000) in a desktop browser and choose
**Explore an example review**. The saved review needs no API key. Stockfish 19
lite, the chessboard, pieces and fonts are served locally. There is no frontend
build step or separate engine installation for the web app.

For new coaching, copy `.env.example` to `.env` if you don't already have one,
set `ANTHROPIC_API_KEY` and restart the app. Enter a public Chess.com username and
select one of the last 20 finished standard games. Coaching sends Fact sheets
to Anthropic and may incur charges. If coaching fails, the completed replay
and engine results remain available.

## Using the board

- The loading screen stays up while Stockfish evaluates the game, checks the
  selected moments more deeply and the coach finishes the review.
- Use Left and Right, Home and End, the move list or the graph to navigate.
  White is ahead at positive scores. The bar follows the board orientation.
- Select a Key moment to read the coaching. **Compare moves** shows the prior
  position with a dashed arrow for the move played and a solid arrow for the
  engine choice. When the moves match, **Before the move** shows one arrow.
- Select a move in an Engine line or move a piece to explore a variation.
  Stockfish scores it in the browser. **Return to game** or Escape restores
  the original replay. Variations have no model calls and disappear on exit.
- **Summary** contains the game summary and Study suggestions. The links
  return to the corresponding Key moments.

## What the annotations mean

These are the app's own rules. They can differ from Chess.com's classifications.

| Mark | Classification | Rule |
|---|---|---|
| !! | Brilliant | The deeper engine chooses a sound sacrifice with at least two legal choices. The best reply captures the offered piece, giving up at least two points of material. The player stays down material through the rest of the sampled line and retains a 50–90% estimated win chance. |
| ! | Only move | The best move keeps an estimated 10–90% win chance and the runner-up loses at least 20 percentage points. |
| ★ | Best | Stockfish's first choice without a more specific positive label. |
| ✓ | Good | Another move costing fewer than 10 percentage points. |
| ?! | Inaccuracy | Loss of 10 to under 20 percentage points. |
| ? | Mistake | Loss of 20 to under 30 percentage points. |
| ?? | Blunder | Loss of at least 30 percentage points. |

The graph uses the first pass for every position. Selected moves get deeper
classifications and coaching, so their reported win chances may differ from
the graph. The Brilliant rule deliberately misses sacrifices that the opponent
declines or that need a longer line to understand.

An **Unverified explanation** failed a check after one retry. Checks cover move
mentions, classification and standing. They cannot verify every tactical claim
in prose. Only checked explanations contribute to the summary.

## Evaluation

Grounded explanations (the Fact sheet in the prompt) against an ungrounded baseline (the
move list only), on 27 Key moments from 9 games by players rated about 1100, 1550 and 2200.
Both are scored by the same verifier.

| | Grounded | Ungrounded |
|---|---|---|
| Explanations with an invented move | 0/27 | 10/27 (37%) |
| Invented moves: legal but never graded / illegal | 0 / 0 | 10 / 3 |
| Verdict contradicts the engine | 0/27 | 12/27 (44%) |
| Passed every check | 27/27 | 5/27 (19%) |

Moves the baseline quoted from the actual game don't count as invented. Method, a hand check
of five moments and caveats are in [evals/README.md](evals/README.md).

## Local state and CLI

Run one local worker. Restarting it clears the recent game lists and coaching
jobs. The browser caches up to ten game analyses locally. Model responses and
CLI analyses use `.cache/` by default. The optional CLI uses native Stockfish
on PATH or at `STOCKFISH_PATH` and may report different evaluations.

## Checks

```sh
uv run pytest -q
uv run ruff check .
```

The automated tests make no live Chess.com or model calls. In desktop Chrome,
the [53-move win](https://www.chess.com/game/live/189523117420) previously
produced an empty screen. It now replayed all 106 individual moves through
53...a1=Q+ with three coached positions. The
[22-move loss](https://www.chess.com/game/live/189359775774) followed the actual
14...Nxe5 and finished at 22.Qxg7#. The bundled
[example](https://www.chess.com/game/live/189523119746) uses all 62 individual
moves and coaching for White's moves 19, 23 and 25.

See [the project plan](docs/PLAN.md) for the pipeline and
[third-party credits](coach/static/vendor/README.md) for the engine, board,
rules library and piece licenses. Font licenses ship in
[the fonts directory](coach/static/fonts/).
