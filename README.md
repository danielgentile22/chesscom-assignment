# Chess coach

A local, desktop game review app for the Chess.com AI/ML internship, Option B. Pick one of a
player's recent games, replay every move, explore alternatives and get coaching on up to three
**Key moments**: the positions where the player's move mattered most. Stockfish decides what
happened, Claude explains it, and code checks the moves, verdict and standing in every
explanation before it is shown.

## Run it

With [uv](https://docs.astral.sh/uv/) installed (it fetches Python itself), from the project
root:

```sh
uv run uvicorn coach.app:app
```

Or with Docker, which needs nothing else installed:

```sh
docker build -t chess-coach .
docker run --rm -p 8000:8000 chess-coach                    # examples only, no key
docker run --rm -p 8000:8000 --env-file .env chess-coach    # with your .env, for new coaching
```

Open [localhost:8000](http://localhost:8000) in a desktop browser and choose one of the two
example reviews: a 3-minute game between two top players, or Morphy's Opera Game (Paris, 1858),
reviewed from Morphy's side. The examples need no API key, and there is no frontend build or
separate engine install: Stockfish 19 lite, the board, pieces and fonts are served locally.

For new coaching, copy `.env.example` to `.env`, set `ANTHROPIC_API_KEY` and restart (with
Docker, pass `--env-file .env`; write the key without quotes, since Docker keeps them). Enter a
public Chess.com username and pick one of the last 20 finished standard games. Coaching sends
fact sheets to Anthropic and may incur charges. If coaching fails, the replay and engine results
stay available.

## How it works

```text
Chess.com API ──► Fetch ──► Analyze (Stockfish) ──► Fact sheets ──► Explain (Claude) ──► Verify ──► Summarize
                  last 20     pass 1: every move      one per          one call per        code only    from verified
                  games       pass 2: 3 Key moments   Key moment       Key moment          + 1 retry    explanations
```

1. **Fetch** ([coach/fetch.py](coach/fetch.py)) reads the player's monthly archives from the
   Published Data API and keeps the last 20 finished standard games.
2. **Analyze** runs Stockfish twice. The first pass scores every move for the graph and move
   list. Up to three Key moments are chosen from the reviewed player's moves by win probability
   lost (Lichess's win-chance formula with this app's own cutoffs, [listed
   below](#what-the-annotations-mean)). One slot is kept for a strong move when the game has
   one, and empty slots are filled with instructive positions, so a clean game still gets
   coaching. The second, deeper pass checks only those moments, with the engine's top three
   moves and their lines. The web app runs both passes in a browser Web Worker
   ([ADR 0004](docs/adr/0004-browser-analysis.md)); the CLI and the evaluation use native
   Stockfish ([coach/analyze.py](coach/analyze.py)).
3. **Fact sheets** ([coach/facts.py](coach/facts.py)) hold everything the coach may use about a
   moment, computed in code: win chances before and after, the classification, material, pieces
   left in danger, and, for every move of every engine line, whether it checks, captures,
   threatens or defends something, with pieces named by colour.
4. **Explain** ([coach/explain.py](coach/explain.py)) makes one Claude call per Key moment,
   concurrently, with structured JSON output.
5. **Verify** ([coach/verify.py](coach/verify.py)) is plain code. Every move an explanation
   mentions must be in its fact sheet, a run of quoted moves must follow one engine line in
   order, and the verdict and "who stands better" must match the engine. A failure gets one
   retry carrying the verifier's exact complaint; a second failure is shown as **Unverified**.
6. **Tried moves** reuse steps 2 to 5. When the player plays a different move at a Key moment
   ([coach/tries.py](coach/tries.py)), the browser runs the deep search restricted to that move,
   the server grades it with the same classification code, and its fact sheet compares it with
   the game move.
7. **Summarize** writes a two-sentence recap and one or two study suggestions from the verified
   explanations only, and names no moves.

The guiding rule is [ADR 0001](docs/adr/0001-engine-judges-model-explains.md): the engine judges
moves, the model only explains them. [ADR 0002](docs/adr/0002-narrow-model-calls-and-closed-fact-sheet.md)
records why the work is split into narrow calls with a closed list of allowed moves.

## Context and prompting strategy

- **One moment per call.** Each Explain call sees one fact sheet and nothing else, so a bad
  answer traces to one input, and the three calls run in parallel.
- **Facts computed in code.** Language models are unreliable at reading a position from FEN, so
  the fact sheet states what code can work out, for every move of every line: "`20. Ne6`:
  attacks Black's queen on d8", "`23. Be4`: defends pieces under attack: White's knight on f3",
  the material at the end of each line (marked when the line stops mid-exchange), "the next
  best move would have left a 50% win chance". The coach may say a piece attacks or guards
  something only when a note says so. The FEN is included for reference only.
- **A closed list of moves, kept per line.** The fact sheet ends with every move the coach may
  mention, and quoted runs must follow one line in order, so a move can't be borrowed from
  another line. Moves go in backticks so the verifier can find them; squares don't, so they
  aren't mistaken for pawn moves.
- **The engine's verdict is passed in.** The model must echo the engine's classification and
  standing, and the verifier rejects any disagreement, so the labels shown are always the
  engine's. The prose is steered by the verdict but not checked: a sentence praising a blunder
  wouldn't be caught.
- **Specific feedback on a retry.** A failed check goes back as a correction the model can act
  on ("`d3` is not in the fact sheet's moves") instead of a blind resample.
- **Depth by rating.** The prompt asks for basic ideas below 1200 and concrete lines above 2000.
  This isn't evaluated.
- **Summary from checked text only.** Unverified explanations don't feed the summary.
- **Model:** Claude Opus 5.5 at medium effort. Answers are cached on disk by prompt version,
  model, prompt and schema, so re-runs are free.

## Evaluation

Three ways of explaining the same 27 Key moments, from 9 games by players whose rapid ratings
were about 1100, 1550 and 2200 (the games include other time controls and ratings), all scored
by the same verifier:

- **Grounded:** the app's prompt, the fact sheet.
- **Engine only:** the game's moves plus the engine's verdict, win chances, standing, the line
  after the move played and the engine's best line. No per-move facts, no material, no closed
  list of moves, no retry. This separates what the engine results give from what the fact
  sheet adds.
- **Ungrounded:** the game's moves only.

| Run 3 | Grounded | Engine only | Ungrounded |
|---|---|---|---|
| Explanations with an invented move | 0/27 | 1/27 | 12/27 |
| Verdict or standing contradicts the engine | 0/27 | 0/27 | 15/27 |
| Moves mentioned | 322 | 124 | 113 |
| False claims in a hand check of five | 0 | 2 | not counted |

Grounded and engine only are both told the verdict and standing, so their zeros in the second
row are expected; that row shows how often a model left to judge the position disagrees with
the engine. The hand check was done claim by claim by the coding agent at my request, against
each fact sheet and the board; I reviewed its findings.

**Most of the gain comes from the engine results.** Given only the verdict and best line, the
model almost stopped inventing moves and never contradicted the engine. The fact sheet adds
three narrower things:

- **Accurate prose.** In the five hand-checked moments, the engine-only coach made two false
  claims: that `Nd5` "ignored" a threat to b4 (it defends b4, but can be traded off), and that
  a knight "could have hopped to e3 and forked your queen and rook" (a bishop covers e3). The
  grounded coach made none. Its material counts, attacks and defences all matched a note; two
  true claims (a pin and a safety claim) had no note behind them.
- **More to work with.** The grounded coach cited about 2.6 times as many moves, because the
  fact sheet carries three engine lines instead of one, with facts for every move.
- **A guarantee rather than a rate.** One engine-only explanation invented a move. In the
  grounded coach an invented move can't pass: it triggers a retry, then the Unverified label.

The ungrounded baseline was run three times (10, 2 and 12 explanations with an invented move out
of 27), so its rate is noisy; its disagreement with the engine is steady. Engine only was run
once, and five explanations is a small sample, so the prose comparison is an early signal.
Passing the verifier doesn't make the prose right: a review of an earlier run found material
claims carried past the point the fact sheet gave them for and a false "guards" claim, which led
to the end-of-line material and defence facts above. Method, all runs and caveats:
[evals/README.md](evals/README.md).

## Limitations

- Prose claims aren't checked automatically. The verifier checks moves, runs of moves, the
  verdict and the standing. Every move in every line has computed facts, so a claim like
  "`Nf2+` forks your king and queen" can be traced to the fact sheet, but nothing enforces it,
  and "this weakens the dark squares" has no fact behind it at all. The example review shows
  the gap: every check passes, yet four phrases are wrong. The summary says `Rad1` moved the
  rook "off the back rank" (a1 to d1 stays on it). The `Be4` explanation says the bishop keeps
  the h3 pawn from falling by shielding the knight on f3; h3 is actually safe because `Bxh3`
  runs into 24. Bxc6, forking both rooks. The `Bd3` tried move says Black "must" answer `Rac8`
  (`Qd6` is nearly as good). The `Ne5` tried move says material "stays level for now" where
  White is a pawn down until it recaptures on c3. The Opera Game example has one more: at
  10. Nxb5 and in the `Bxb5` tried move, a line ending `Bxf6 gxf6` is called two pawns down
  "though you could recapture on f6", but `Nxf6+` there loses the knight to `Qxf6`. I left the
  model's text as written rather than correct it by hand.
- Only three moments are coached, chosen by size with a slot kept for a strong move; other
  mistakes are labelled in the move list but not explained.
- The first pass can miss things. Moments are chosen from a shallow search, so a tactic that
  only shows at depth 18 may never reach the deep pass.
- Engine scores vary slightly between runs, between the browser and native builds, and with
  the time caps. Each review is cached, so one review stays consistent.
- The browser is trusted to report engine scores honestly. That's fine locally; a hosted
  version would need server-side analysis.
- Bare pawn pushes without backticks ("e4") can't be told apart from squares, so they're only
  checked when backticked, which the prompt requires.
- Tried moves are one move deep. A longer variation would include opponent moves the player
  chose, so its score wouldn't grade the player's move fairly.
- There are no free-form follow-up questions yet: you can ask about a move, but not ask why.
- Local and single user: one coaching job at a time, desktop layout only.

## What I'd do next

1. Follow-up questions about a Key moment, answered from the same fact sheet and checked by the
   same verifier.
2. Have the model cite its facts. Each claim would point to the fact sheet line it rests on, so
   prose could be checked too.
3. Rating-aware moments with Maia, which predicts how likely a player at a given rating is to
   find a move. That separates a hard only move from an obvious one, and a natural-looking
   blunder from a careless one.
4. Patterns across games: the same lesson showing up in several of the last 20 games is the
   best study advice.
5. A larger evaluation: more games, more runs per moment and a second human rater for the
   prose.

## Time spent

About 4 hours 40 minutes of work, against the brief's suggested 4 hours. Most of it was done
in one sitting on 2026-12-13, from 07:46 to 12:54, a span of about 5 hours 10 minutes that
includes breaks. Two short final additions followed at 17:00: a second example review, so the
app can be viewed without an API key in more than one game, and a Docker option for running it.
The logged work sessions add up to 168 minutes; the other 112 minutes of work fell between them and aren't split by part. The
per-session log is in [TIMELOG.md](TIMELOG.md).

| Part | Minutes |
|------|---------|
| Setup | 10 |
| Planning | 50 |
| Core build | 18 |
| Prompt and context engineering | 5 |
| Frontend | 33 |
| Testing and evaluation | 41 |
| Write-up | 11 |
| **Logged sessions** | **168** |
| Other work between sessions (not split by part) | 112 |
| **Total work** | **280** |

## AI usage

Claude Code and OpenAI Codex wrote the code; Codex built the web page, the browser engine and
the layout prototypes. In a planning session the agent proposed options with a recommendation
and I chose, recorded in [docs/PLAN.md](docs/PLAN.md), [GLOSSARY.md](GLOSSARY.md) and
[docs/adr/](docs/adr/). Several key calls were mine: Key moments that include strong moves, not
just mistakes; two analysis passes with a score for every move; one narrow model call per step
so each can be checked; Opus over the suggested Sonnet; a loading screen instead of a board that
fills in live; and the engine-only evaluation arm. I reviewed each step's output before moving
on and tested the app in the browser. For example, I caught that the first version showed only
the critical moves instead of the whole game, and that the summary panel referred to a feature
that didn't exist yet. Three AI models (Claude, GPT and Gemini) then reviewed the repo read-only
against the brief over four rounds, and I directed the fixes.

The agent conversation is in [transcripts/](transcripts/): messages only, without tool calls;
the commits record the changes.

## Using the app

- A loading screen stays up while Stockfish evaluates the game, deepens the selected moments and
  the coach finishes the review.
- Navigate with Left and Right, Home and End, the move list or the graph. Positive scores mean
  White is ahead; the bar follows the board orientation.
- Select a Key moment to read its coaching. **Compare moves** shows the prior position with a
  dashed arrow for the move played and a solid arrow for the engine's choice; when they match,
  **Before the move** shows one arrow.
- Select a move in an engine line, or move a piece, to explore a variation. Stockfish scores it
  in the browser, with no model calls. **Return to game** or Escape restores the replay.
- **Explain this move:** at a Key moment, choose **Compare moves**, play a different move and
  select **Explain this move**. Stockfish grades it as the deep pass grades a game move, and the
  coach explains it with the same prompt and verifier, compared with the game move. One model
  call per new move, cached after that. In the examples, the engine's alternatives at each Key
  moment are pre-explained and work without an API key; other moves need one.
- **Summary** holds the game recap and study suggestions, with links back to their Key moments.

### What the annotations mean

These are the app's own rules and can differ from Chess.com's classifications.

| Mark | Classification | Rule |
|---|---|---|
| !! | Brilliant | You play the engine's top move and it's a sacrifice: it isn't your only legal move, the best reply takes the piece for at least two points of material, you stay down material for the rest of the line, and you keep a 50–90% win chance. |
| ! | Only move | The best move keeps a 10–90% win chance and the runner-up loses at least 20 percentage points. |
| ★ | Best | Stockfish's first choice without a more specific positive label. |
| ✓ | Good | Another move costing fewer than 10 percentage points. |
| ?! | Inaccuracy | Loss of 10 to under 20 percentage points. |
| ? | Mistake | Loss of 20 to under 30 percentage points. |
| ?? | Blunder | Loss of at least 30 percentage points. |

The graph uses the first pass for every position; selected moves get deeper classifications, so
their win chances may differ from the graph. The Brilliant rule deliberately misses sacrifices
the opponent declines or that need a longer line to understand.

## Local state, CLI and checks

Run one local worker. Restarting it clears the recent game lists and coaching jobs. The browser
caches up to ten game analyses. Model responses and CLI analyses use `.cache/`. The optional CLI
uses native Stockfish on PATH or at `STOCKFISH_PATH` and may report different evaluations.

Each example review is rebuilt from its committed game and browser engine results in
`coach/example/<name>/` with `uv run python -m coach.example <name>` (`blitz` or `opera`; no
name rebuilds both; needs an API key). It rewrites `coach/static/examples/<name>.json` and the
pre-explained tried moves in `coach/example/<name>/tries.json`. The Opera Game's engine results
came from the app's own browser engine, run in headless Chrome.

```sh
uv run pytest -q
uv run ruff check .
```

The automated tests make no live Chess.com or model calls. The agents checked three games in
desktop Chrome, and I reviewed the results: the
[53-move win](https://www.chess.com/game/live/189523117420) replays all 106 moves through
53...a1=Q+ with three coached positions; the [22-move loss](https://www.chess.com/game/live/189359775774)
follows the actual 14...Nxe5 and finishes at 22.Qxg7#; the bundled
[blitz example](https://www.chess.com/game/live/189523119746) uses all 62 moves, with coaching
for White's moves 19, 23 and 25; the [Opera Game](https://en.wikipedia.org/wiki/Opera_Game)
example replays all 33 moves to 17. Rd8#, with coaching for Morphy's moves 10, 12 and 17.

See [the project plan](docs/PLAN.md) for the pipeline and
[third-party credits](coach/static/vendor/README.md) for the engine, board, rules library and
piece licenses. Font licenses ship in [the fonts directory](coach/static/fonts/).
