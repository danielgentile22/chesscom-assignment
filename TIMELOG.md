# Time log

Time spent on the take-home, split by part of the project. Times are wall-clock, Eastern Time. The assignment suggests about 4 hours.

About 4 hours 30 minutes (270 minutes) of work in all. It was done in one sitting on 2026-12-13, from 07:46 to 12:54, a span of 308 minutes that includes breaks. The sessions below add up to 158 minutes; the other 112 minutes of work fell between them and aren't split by part.

| Date | Start | End | Minutes | Part | Notes |
|------|-------|-----|---------|------|-------|
| 2026-12-13 | 07:46 | 07:51 | 5 | Setup | Repo created, assignment read |
| 2026-12-13 | 07:51 | 08:40 | 49 | Planning | Design decisions: stack, scope, architecture (glossary, ADRs, plan) |
| 2026-12-13 | 08:40 | 08:48 | 8 | Core build | Fetch, analyze, fact sheets, tests (20 passing) |
| 2026-12-13 | 09:13 | 09:19 | 6 | Core build | Explain and verify stages, pipeline, command line, first live review (35 tests passing) |
| 2026-12-13 | 09:23 | 09:31 | 8 | Frontend | FastAPI review jobs, game picker, interactive board, example review, browser checks and setup docs (42 tests passing) |
| 2026-12-13 | 09:44 | 09:45 | 1 | Planning | UI requirements round 1, checked two game records and documented full replay cases |
| 2026-12-13 | 10:04 | 10:19 | 15 | Frontend | Browser Stockfish, full replay, coaching positions, annotations, variations, desktop layout prototypes and verification (48 tests passing) |
| 2026-12-13 | 10:26 | 10:27 | 1 | Frontend | Adopted desktop layout B, checked replay controls and Summary at five desktop sizes |
| 2026-12-13 | 10:30 | 10:38 | 8 | Testing and evaluation | Grounded vs ungrounded evaluation on 27 Key moments, fairness fixes to scoring, hand check of five, write-up (51 tests passing) |
| 2026-12-13 | 10:49 | 10:51 | 2 | Write-up | README: system design, context and prompting strategy, limitations, next steps, time spent, AI usage |
| 2026-12-13 | 10:51 | 10:56 | 5 | Prompt and context engineering | Per-move facts for every engine line, per-line allowed moves and run check, evaluation rerun with variance write-up (57 tests passing) |
| 2026-12-13 | 11:06 | 11:10 | 4 | Core build | Explain this move: Tried move grading, Fact sheet and endpoint, board button, end-to-end check in Chrome (64 tests passing) |
| 2026-12-13 | 11:13 | 11:17 | 4 | Frontend | Example review rebuilt with the v3 prompt from committed inputs; Explain this move in the example with 8 pre-explained tried moves; checked with and without an API key (67 tests passing) |
| 2026-12-13 | 11:27 | 11:30 | 3 | Write-up | Exported the AI conversation transcript to `transcripts/conversation.md` |
| 2026-12-13 | 11:33 | 11:45 | 12 | Testing and evaluation | Review round 1 by three AI reviewers against the brief; fixes: end-of-line material and defence facts (prompt v4), Tried engine choices keep their deep line, write-up corrections; example rebuilt and checked by hand; evaluation run 3 (68 tests passing) |
| 2026-12-13 | 11:45 | 11:52 | 7 | Testing and evaluation | Review round 2; fixes: lines that stop mid-exchange are marked, notes no longer read as "no checks available"; example rebuilt and evaluation run 3 re-asked for the grounded side, both checked by hand (69 tests passing) |
| 2026-12-13 | 11:52 | 11:59 | 7 | Testing and evaluation | Review round 3; documented the example's remaining prose slips as a limitation, write-up corrections |
| 2026-12-13 | 11:59 | 12:01 | 2 | Testing and evaluation | Review round 4; synced two README lines the reviewers flagged |
| 2026-12-13 | 12:08 | 12:11 | 3 | Write-up | Appended the review session, with the reviewers' reports, to `transcripts/conversation.md` |
| 2026-12-13 | 12:31 | 12:36 | 5 | Testing and evaluation | Engine-only middle condition (engine verdict and best line, no Fact sheet) added to the evaluation and run; hand check of its five explanations; write-ups rewritten around three conditions (70 tests passing) |
| 2026-12-13 | 12:51 | 12:54 | 3 | Write-up | Appended the evaluation follow-up to `transcripts/conversation.md` |
| 2026-12-13 | 17:00 | 17:05 | 5 | Frontend | Final addition: a second example review (Morphy's Opera Game, reviewed as Morphy), so the finished app can be viewed without an API key in more than one game; engine results from the browser engine, coaching and 6 pre-explained tried moves (all verified, one misleading phrase documented); home page offers both examples; this session appended to the transcript (75 tests passing) |
| 2026-12-13 | 17:12 | 17:17 | 5 | Setup | Docker option: Dockerfile on the uv image (non-root, no secrets in the image), README run steps, clearer `.env.example`; image checked without a key (both examples, pre-explained moves) and with `--env-file .env` (a new move coached) |

## Totals by part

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

The AI agent transcript is exported from the coding session at the end and committed under `transcripts/`: [transcripts/conversation.md](transcripts/conversation.md).
