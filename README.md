# Chess coach

A local Game review app for the Chess.com AI/ML internship, Track B.
Pick a recent game to see up to three Key moments from your side of the board.
Stockfish evaluates the moves. Claude explains what happened and what to practise.

## Run the web app

With [uv](https://docs.astral.sh/uv/) installed, run this from the project root.

```sh
uv run uvicorn coach.app:app
```

Open [localhost:8000](http://localhost:8000) and choose **Explore an example review**.
The saved review works without Stockfish or an API key. The board, pieces and fonts
are served locally. There is no frontend build step.

## Review a different game

1. Install Stockfish with `brew install stockfish` on macOS or `sudo apt install stockfish` on Debian or Ubuntu.
2. Copy `.env.example` to `.env` if you don't already have one. Set `ANTHROPIC_API_KEY`.
   If Stockfish isn't on your PATH, set `STOCKFISH_PATH` to the executable.
3. Restart the app. Enter a public Chess.com username and select one of the last
   20 finished standard games. New reviews send Fact sheets to Anthropic and may incur API charges.

Select a Key moment to see the position before the move. A dashed arrow marks the
move played and a solid arrow marks Stockfish's choice. When the two agree, one
arrow represents both. Select any move under the board to follow that line.
**Before the move** restores the arrows. The moves after the first move in each
line are engine continuations and can differ from the actual game.

An **Unverified explanation** failed a check after one retry. The checks cover
move mentions, classification and standing. They cannot verify every tactical
claim in prose. Only checked explanations contribute to the summary.

Run one local server worker. It handles one review at a time. Restarting it
clears the recent games and review jobs. Engine and model caches persist under
`.cache/` by default.

## Checks

```sh
uv run pytest -q
uv run ruff check .
```

The automated tests make no live Chess.com or model calls. A browser check used
a live Chess.com lookup for Tenergy19 and the cached review of
[the blitz game against Uncle_Onizuka](https://www.chess.com/game/live/189523119746).
The example includes the same three positions, before White's moves 19, 25 and 27.

See [the project plan](docs/PLAN.md) for the pipeline and
[board credits](coach/static/vendor/README.md) for the board and piece licenses.
Public Sans and Source Serif 4 ship under the SIL Open Font License in
[the fonts directory](coach/static/fonts/).
