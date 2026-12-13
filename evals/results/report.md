# Evaluation: grounded vs ungrounded explanations

27 Key moments from 9 games, three players (rapid ratings about 1100, 1550 and 2200). Model `claude-opus-5-5`. Every explanation is checked by the same verifier against the same Fact sheet.

| | Grounded, as shipped (after one retry) | Grounded, first answer | Ungrounded baseline |
|---|---|---|---|
| Passed every check, quoting the game allowed | 27/27 (100%) | 27/27 (100%) | 11/27 (41%) |
| Passed the app's own check (Fact sheet moves only) | 27/27 (100%) | 27/27 (100%) | 5/27 (19%) |
| Moves mentioned | 298 | 298 | 93 |
| Outside the Fact sheet but played in the game (not counted as invented) | 0 | 0 | 23 |
| Invented, legal but never graded by the engine | 0 | 0 | 2 |
| Invented, illegal in every position of the moment | 0 | 0 | 0 |
| Runs of moves spliced from different lines | 0 | 0 | 0 |
| Explanations with an invented move | 0/27 (0%) | 0/27 (0%) | 2/27 (7%) |
| Verdict contradicts the engine | 0/27 (0%) | 0/27 (0%) | 9/27 (33%) |
| Standing contradicts the engine | 0/27 (0%) | 0/27 (0%) | 8/27 (30%) |
| No answer (refused or failed) | 0 | 0 | 0 |

## By rating band (grounded as shipped / ungrounded: explanations with an invented move)

| Band | Grounded | Ungrounded |
|---|---|---|
| ~1100 | 0/9 (0%) | 0/9 (0%) |
| ~1550 | 0/9 (0%) | 2/9 (22%) |
| ~2200 | 0/9 (0%) | 0/9 (0%) |

Grounded answers that needed the retry: 0 of 27.
