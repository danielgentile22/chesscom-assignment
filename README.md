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

## How it works

```text
Chess.com API ──► Fetch ──► Analyze (Stockfish) ──► Fact sheets ──► Explain (Claude) ──► Verify ──► Summarize
                  last 20     pass 1: every move      one per          one call per        code only    from verified
                  games       pass 2: 3 Key moments   Key moment       Key moment          + 1 retry    explanations
```

1. **Fetch** ([coach/fetch.py](coach/fetch.py)) reads the player's monthly archives from
   Chess.com's Published Data API and keeps the last 20 finished standard games.
2. **Analyze** runs Stockfish twice. The first pass scores every move for the graph and the
   move list. Up to three **Key moments** are then chosen from the Reviewed player's moves
   by win probability lost (Lichess's formula for win chances, with this app's own
   cutoffs, listed below), keeping a strong move when the
   game has one and filling empty slots with instructive positions, so a clean game still
   gets coaching. The second, deeper pass checks only those moments, with the
   engine's top three moves and their continuations. In the web app both passes run in a
   browser Web Worker ([ADR 0004](docs/adr/0004-browser-analysis.md)); the CLI and the
   evaluation use native Stockfish ([coach/analyze.py](coach/analyze.py)).
3. **Fact sheets** ([coach/facts.py](coach/facts.py)) turn each moment into facts computed
   in code: win chances before and after, the classification, material balance, pieces
   left in danger, and for each candidate move whether it checks, captures or threatens
   something. Those facts are computed for every move of every engine line, with pieces
   named by colour, so the coach doesn't have to read tactics off the board.
4. **Explain** ([coach/explain.py](coach/explain.py)) makes one Claude call per Key moment,
   run concurrently, with structured JSON output.
5. **Verify** ([coach/verify.py](coach/verify.py)) is plain code. Every move an explanation
   mentions must be in its Fact sheet, a run of moves quoted together must follow one
   engine line in order, and its verdict and "who stands better" must match the engine. A failure gets one retry carrying the verifier's exact complaint; a second
   failure is shown marked **Unverified**.
6. **Tried moves** reuse steps 2 to 5: when the player plays a different move at a Key moment
   ([coach/tries.py](coach/tries.py)), the browser runs the deep search restricted to that
   move, the server grades it with the same classification code, and its Fact sheet makes the
   tried move the subject with the game move as a comparison line.
7. **Summarize** writes a two-sentence recap and one or two Study suggestions from the
   verified explanations only, and may name no moves.

The guiding rule is [ADR 0001](docs/adr/0001-engine-judges-model-explains.md): the engine
judges moves, the model only explains them. [ADR 0002](docs/adr/0002-narrow-model-calls-and-closed-fact-sheet.md)
records why the work is split into narrow calls with a closed list of allowed moves.

## Context and prompting strategy

- **One moment per call.** Each Explain call sees a single Fact sheet and nothing else, so
  a bad answer can be traced to one input and fixed there, and the three calls run in
  parallel.
- **Facts, not a board.** Models read board diagrams and FEN poorly, so the Fact sheet
  states what code can work out, for every move of every line: "`20. Ne6`: attacks
  Black's queen on d8", "`23. Be4`: defends pieces under attack: White's knight on f3",
  the material at the end of each line (marked when the line stops mid-exchange), "the next
  best move would have left a 50% win chance". The coach may say a piece attacks or guards
  something only when a note says so. The FEN is included only for reference.
- **A closed list of moves, kept per line.** The Fact sheet ends with every move the coach
  may mention, and a run of moves must follow one engine line in order, so a move can't be
  borrowed from another line. Moves must be written in backticks so the verifier can find
  them, and squares must not be, so they aren't mistaken for pawn moves.
- **The verdict is given, not asked for.** The model must echo the engine's classification
  and standing, and the verifier rejects any disagreement, so the labels shown are always
  the engine's. The prose is steered by the same verdict but not checked: a sentence
  praising a blunder wouldn't be caught.
- **Feedback, not resampling.** A failed check is sent back as a specific correction ("`d3`
  is not in the fact sheet's moves") instead of silently retrying.
- **Rating-aware depth.** Below 1200 the coach names the basic idea; above 2000 it talks in
  concrete lines.
- **Summary from checked text only:** it uses only explanations that passed the checks.
- **Model:** Claude Opus 5.5 at medium effort, with server-side refusal fallback. Answers are
  cached on disk by prompt version, model, prompt and schema, so re-runs are free.

## Evaluation

Three ways of explaining the same 27 Key moments, from 9 games by players whose rapid
ratings were about 1100, 1550 and 2200 (the games include other time controls and ratings),
all scored by the same verifier:

- **Grounded:** the app's prompt, the Fact sheet.
- **Engine only:** the game's moves plus the engine's verdict, win chances, standing, the
  line after the move played and the engine's best line. No per-move facts, no material, no
  closed list of moves, no retry. This separates what the engine results give from what the
  Fact sheet adds.
- **Ungrounded:** the game's moves only.

| Run 3 | Grounded | Engine only | Ungrounded |
|---|---|---|---|
| Explanations with an invented move | 0/27 | 1/27 | 12/27 |
| Verdict or standing contradicts the engine | 0/27 | 0/27 | 15/27 |
| Moves mentioned | 322 | 124 | 113 |
| False claims in a hand check of five | 0 | 2 | |

**Most of the gain comes from the engine results, not the Fact sheet.** Given only the
verdict and best line, the model stopped inventing moves almost entirely and never
contradicted the engine. What the Fact sheet adds is narrower:

- **Accurate prose.** In the five hand-checked moments, the engine-only coach made two false
  claims: that `Nd5` "ignored" a threat to b4 (it defends b4, but can be traded off), and
  that a knight "could have hopped to e3 and forked your queen and rook" (a bishop covers
  e3). The grounded coach made none. Its material counts, attacks and defences all matched a
  note, and two true claims (a pin and a safety claim) had no note behind them.
- **More to work with.** The grounded coach cited about 2.6 times as many moves, because the
  Fact sheet carries three engine lines instead of one, with facts for every move.
- **A guarantee rather than a rate.** One engine-only explanation invented a move; the
  grounded coach can't, because the verifier and its retry stand behind the closed list.

The ungrounded baseline was run three times (10, 2 and 12 explanations with an invented
move out of 27), so its rate is noisy; its disagreement with the engine is not. Engine only
was run once, and five explanations is a small hand check, so the prose comparison is
suggestive, not settled. Passing the verifier doesn't make the prose right: a review of an
earlier run found material claims carried past the point the Fact sheet gave them for and a
false "guards" claim, which led to the end-of-line material and defence facts described
above. Method, all runs and caveats are in [evals/README.md](evals/README.md).

## Limitations

- **Prose claims aren't checked automatically.** The verifier checks moves, runs of moves,
  the verdict and the standing. Every move in every engine line comes with computed facts
  (checks, captures, threats, defences, material at the end of the line), so a claim like
  "`Nf2+` forks your king and queen" can be traced to the Fact sheet, but nothing enforces
  that. A sentence such as "this weakens the dark squares" has no fact behind it at all.
  The example review shows the gap: every check passes, yet three phrases are wrong. The
  summary says `Rad1` moved the rook "off the back rank" (a1 to d1 stays on it), the `Bd3`
  Tried move says Black "must" answer `Rac8` (`Qd6` is nearly as good), and the `Ne5` Tried
  move says material "stays level for now" where White is a pawn down until it recaptures
  on c3. I left the model's text as it was written rather than correct it by hand.
- **Only three moments are coached.** A game with more decisive mistakes gets coaching on
  up to three, chosen by size, with a slot kept for a strong move when the game has one; the
  rest are labelled in the move list but not explained.
- **The first pass can miss things.** Moments are chosen from a shallow search; a tactic
  that only shows at depth 18 may never reach the deep pass.
- **Engine scores vary slightly** between runs, between the browser and native builds, and
  with the time caps. Each review is cached, so one review stays consistent.
- **The browser is trusted** to report engine scores honestly. Fine locally; a hosted
  version would need server-side analysis.
- **Bare pawn pushes** written without backticks ("e4") can't be told apart from squares in
  prose, so they're only checked when backticked, which the prompt requires.
- **Tried moves are one move deep.** The coach explains a single move played at a Key
  moment. A longer variation would include opponent moves the player chose, so its score
  wouldn't grade the player's move fairly.
- **No free-form follow-up questions** yet: you can ask about a move, not ask why.
- **Local, single user:** one coaching job at a time, desktop layout only.

## What I'd do next

1. **Follow-up questions** about a Key moment, answered from the same Fact sheet and
   checked by the same verifier.
2. **Ask the model to cite its facts.** Each claim would point to the Fact sheet line it
   rests on. The per-move facts already exist, so prose could then be checked too.
3. **Rating-aware moments with Maia.** Maia predicts how likely a player at a given rating
   is to find a move. That would separate a hard Only move from an obvious one, and a
   natural-looking blunder from a careless one.
4. **Patterns across games:** the same Lesson showing up in several of the last 20 games
   is the best study advice.
5. **A larger evaluation:** more games, more runs per moment (the baseline varies a lot
   between runs) and a second human rater for the prose.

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
- **Explain this move:** at a Key moment, choose **Compare moves**, play a different move on
  the board and select **Explain this move**. Stockfish grades it in the browser exactly as
  the deep pass grades a game move, and the coach explains it with the same prompt and the
  same verifier, compared against the move you played in the game. One model call per new
  move, cached after that. In the example review, the engine's alternatives at each Key
  moment are pre-explained, so they work without an API key; other moves need one.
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

## Local state and CLI

Run one local worker. Restarting it clears the recent game lists and coaching
jobs. The browser caches up to ten game analyses locally. Model responses and
CLI analyses use `.cache/` by default. The optional CLI uses native Stockfish
on PATH or at `STOCKFISH_PATH` and may report different evaluations.

The example review is rebuilt from the committed game and browser engine results in
`coach/example/`, with the current prompt: `uv run python -m coach.example` (needs an API
key). It rewrites `coach/static/example.json` and the pre-explained tried moves in
`coach/example/tries.json`.

## Checks

```sh
uv run pytest -q
uv run ruff check .
```

The automated tests make no live Chess.com or model calls. Checked by hand in desktop
Chrome: the [53-move win](https://www.chess.com/game/live/189523117420) replays all 106
individual moves through 53...a1=Q+ with three coached positions. The
[22-move loss](https://www.chess.com/game/live/189359775774) follows the actual
14...Nxe5 and finishes at 22.Qxg7#. The bundled
[example](https://www.chess.com/game/live/189523119746) uses all 62 individual
moves and coaching for White's moves 19, 23 and 25.

See [the project plan](docs/PLAN.md) for the pipeline and
[third-party credits](coach/static/vendor/README.md) for the engine, board,
rules library and piece licenses. Font licenses ship in
[the fonts directory](coach/static/fonts/).

## Time spent

About 158 minutes of logged work, against the brief's suggested 4 hours. The per-session log is in [TIMELOG.md](TIMELOG.md).

| Part | Minutes |
|------|---------|
| Setup | 5 |
| Planning | 50 |
| Core build | 18 |
| Prompt and context engineering | 5 |
| Frontend | 28 |
| Testing and evaluation | 41 |
| Write-up | 11 |
| **Total** | 158 |

## AI usage

Built with two coding agents: Claude Code for most of the project, and OpenAI Codex for the
web page, the browser engine and the layout prototypes. Every design decision was made with
me in a question-and-answer planning session, recorded in [docs/PLAN.md](docs/PLAN.md),
[GLOSSARY.md](GLOSSARY.md) and [docs/adr/](docs/adr/). The agent conversation is in
[transcripts/](transcripts/), with the messages only; the tool calls are left out, and the
commits record the changes they made. In a second session, appended to the same file, review
rounds had three AI models (Claude, GPT and Gemini) review the repo read-only against the brief. The last commits fix
what they found: material claims that ran past the point the Fact sheet gave them for or
stopped in the middle of an exchange, an unsupported "guards" claim in the example, notes
misread as "no checks available", Tried moves graded from a second search, and write-up
claims the code didn't back.
