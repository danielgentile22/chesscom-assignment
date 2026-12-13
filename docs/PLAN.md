# Plan

Design decisions from the planning session on 2026-12-13. Terms are defined in `GLOSSARY.md`; the architectural decisions are in `docs/adr/`.

## Core flow

Enter a Chess.com username and pick one of the last 20 games. The **Game review** must include the complete **Game replay** for both sides, even with zero **Key moments**. Keep the actual moves distinct from hypothetical **Engine lines**. Coaching covers up to three **Key moments**, each with a **Coaching explanation** and **Lesson**, plus a short summary and **Study suggestions** when available.

## Pipeline

| Stage | Module | Does |
|-------|--------|------|
| 1. Fetch | `coach/fetch.py` | Chess.com archives → last 20 finished standard-chess games (PGN, players, ratings, time control, opening, result) |
| 2. Analyze | `coach/analyze.py` | Browser Stockfish scores all positions at depth 12 with two choices, then checks only the selected Key moments at depth 18 with three choices |
| 3. Facts | `coach/facts.py` | Build one **Fact sheet** per moment |
| 4. Explain | `coach/explain.py` | One model call per moment (run concurrently), JSON out; then one Summarize call over verified explanations |
| 5. Verify | `coach/verify.py` | Code only: moves legal and in the fact sheet, verdict matches engine; one retry with feedback, else mark unverified |
| 6. UI | `coach/app.py`, `coach/static/` | Desktop loading screen, browser engine, FastAPI coaching job, complete Game replay, annotations, graph and interactive variations |
| 7. Evaluate | `evals/` | Grounded vs ungrounded on the same moments: 9 games, 3 players at about 1100, 1550 and 2200; count invented moves (moves played in the game don't count), illegal moves, contradictions; hand-check 5 |

Stages pass typed models: `Game`, `KeyMoment`, `FactSheet`, `Explanation`, `VerifiedReview`.

## Settings (all tunable)

- **Classification:** drop in win probability (Lichess formula). Inaccuracy ≥10, mistake ≥20, blunder ≥30 percentage points.
- **Only move:** player chose the engine's best move, the second-best loses ≥20 points, and the position is undecided (player's win probability 10–90% before the move).
- **Key moments:** Rank the Reviewed player's swings, reserving a strong find when available. Fill remaining slots with instructive choices ranked by the gap between alternatives, preferring separated positions. Skip the first five moves unless the game has no later decisions. Keep at most three positions.
- **Engine:** A single browser worker uses 0.5 s and 4 s search caps respectively. The native CLI uses up to four threads with the same caps. See ADR 0004.
- **Model:** Claude Opus 5.5 (`claude-opus-5-5`), name set in `.env`. Responses cached on disk by fact-sheet content and prompt version.

## Fact sheet contents

Per moment: move number, clock time left, FEN, the move played and the engine's top 3 moves, each with a 4–6-move line, win probability before and after, classification, and computed facts (material balance, pieces left undefended, and for every move of every line whether it checks, captures or threatens, with pieces named by colour); allowed moves kept per line. Per game: ratings, time control, opening, result. No text drawing of the board.

## Running

`uv run uvicorn coach.app:app` for desktop review. Only the CLI requires a separate Stockfish installation.

## Testing

pytest on fixed sample games for classification, **Only move** detection, moment selection and the verifier; no live Chess.com or model calls. One manual end-to-end run written up in the README.

### Game replay acceptance cases

Both games were checked end to end in desktop Chrome.

- The original analysis found no Key moments. With three teaching positions now selected, [the 53-move win](https://www.chess.com/game/live/189523117420) must still show the starting position and all 106 moves by the two sides through 53...a1=Q+.
- With three **Key moments**, [the 22-move loss](https://www.chess.com/game/live/189359775774) must follow 13...Qc7 14.e5 with the actual 14...Nxe5 and continue through 22.Qxg7#. The engine's 14...Nxd4 belongs only to an **Engine line**.

## Build order (about 4 hours)

1. Planning: 0:30
2. Core (fetch, analyze, facts, explain, verify): 1:45
3. Frontend: 0:45
4. Tests and evaluation: 0:30
5. Write-up: 0:30

## Tried moves

At a Key moment the player can play a different move and ask the coach about it. The browser searches the Key moment position restricted to that move at the deep pass's depth and time cap; the server grades it with the same `_moment` classification against the moment's deep lines and explains it with the same Explain prompt and verifier. Single moves only.

## After the core works

1. Follow-up questions in chat about a reviewed game.
2. Maia 2: how likely a player at this rating was to find the move, to flag rare strong moves and rare blunders. Check its license first.
3. Patterns across the last 10 games.
4. Richer UI.
