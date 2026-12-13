# Plan

Design decisions from the planning session on 2026-12-13. Terms are defined in `GLOSSARY.md`; the architectural decisions are in `docs/adr/`.

## Core flow

Enter a Chess.com username and pick one of the last 20 games. The **Game review** must include the complete **Game replay** for both sides, even with zero **Key moments**. Keep the actual moves distinct from hypothetical **Engine lines**. Coaching covers up to three **Key moments**, each with a **Coaching explanation** and **Lesson**, plus a short summary and **Study suggestions** when available.

## Pipeline

| Stage | Module | Does |
|-------|--------|------|
| 1. Fetch | `coach/fetch.py` | Chess.com archives → last 20 finished standard-chess games (PGN, players, ratings, time control, opening, result) |
| 2. Analyze | `coach/analyze.py` | Stockfish, two passes. Pass 1: every move at depth 12, best move only, to find candidates. Pass 2: about 10 candidates at depth 18 with the top 3 moves. Classify and pick 3 **Key moments** |
| 3. Facts | `coach/facts.py` | Build one **Fact sheet** per moment |
| 4. Explain | `coach/explain.py` | One model call per moment (run concurrently), JSON out; then one Summarize call over verified explanations |
| 5. Verify | `coach/verify.py` | Code only: moves legal and in the fact sheet, verdict matches engine; one retry with feedback, else mark unverified |
| 6. UI | `coach/app.py`, `coach/static/` | FastAPI; `POST` starts a job, page polls `GET /jobs/{id}`; plain HTML/JS with cm-chessboard, one board with selectable Key moments, arrows and playable lines for played and best moves |
| 7. Evaluate | `evals/` | Grounded vs ungrounded on the same moments, about 8 games from 2–3 players at different ratings; count invented moves, illegal moves, contradictions; hand-check about 5 |

Stages pass typed models: `Game`, `KeyMoment`, `FactSheet`, `Explanation`, `VerifiedReview`.

## Settings (all tunable)

- **Classification:** drop in win probability (Lichess formula). Inaccuracy ≥10, mistake ≥20, blunder ≥30 percentage points.
- **Only move:** player chose the engine's best move, the second-best loses ≥20 points, and the position is undecided (player's win probability 10–90% before the move).
- **Key moments:** **Reviewed player**'s moves only, ranked by size, exactly 3 (fewer if the game lacks them), at least one strong move when one exists, opening and decided positions skipped.
- **Engine:** 4 threads; each search stops at its depth or a time cap (0.5 s in pass 1, 4 s in pass 2), whichever comes first, because one sharp position took 33 s to reach depth 18. Results cached per game on disk.
- **Model:** Claude Opus 5.5 (`claude-opus-5-5`), name set in `.env`. Responses cached on disk by fact-sheet content and prompt version.

## Fact sheet contents

Per moment: move number, clock time left, FEN, the move played and the engine's top 3 moves, each with a 4–6-move line, win probability before and after, classification, and computed facts (material balance, pieces left undefended, whether the best move is a check, capture or threat). Per game: ratings, time control, opening, result. No text drawing of the board.

## Running

`uv run` for development, Stockfish installed separately; a Dockerfile with Stockfish built in, for a single command.

## Testing

pytest on fixed sample games for classification, **Only move** detection, moment selection and the verifier; no live Chess.com or model calls. One manual end-to-end run written up in the README.

### Game replay acceptance cases

These checks describe the requested UI revision. The current page only shows **Key moments**.

- With zero **Key moments**, [the 53-move win](https://www.chess.com/game/live/189523117420) must still show the starting position and all 106 moves by the two sides through 53...a1=Q+.
- With three **Key moments**, [the 22-move loss](https://www.chess.com/game/live/189359775774) must follow 13...Qc7 14.e5 with the actual 14...Nxe5 and continue through 22.Qxg7#. The engine's 14...Nxd4 belongs only to an **Engine line**.

## Build order (about 4 hours)

1. Planning: 0:30
2. Core (fetch, analyze, facts, explain, verify): 1:45
3. Frontend: 0:45
4. Tests and evaluation: 0:30
5. Write-up: 0:30

## After the core works

1. Follow-up questions in chat about a reviewed game.
2. Maia 2: how likely a player at this rating was to find the move, to flag rare strong moves and rare blunders. Check its license first.
3. Patterns across the last 10 games.
4. Richer UI.
