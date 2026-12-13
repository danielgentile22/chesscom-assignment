# Evaluation: grounded vs ungrounded explanations

27 Key moments from 9 games, three players (rapid ratings about 1100, 1550 and 2200). Model `claude-opus-5-5`. Every explanation is checked by the same verifier against the same Fact sheet.

| | Grounded, as shipped (after one retry) | Grounded, first answer | Ungrounded baseline |
|---|---|---|---|
| Passed every check, quoting the game allowed | 27/27 (100%) | 27/27 (100%) | 7/27 (26%) |
| Passed the app's own check (Fact sheet moves only) | 27/27 (100%) | 27/27 (100%) | 2/27 (7%) |
| Moves mentioned | 324 | 324 | 113 |
| Outside the Fact sheet but played in the game (not counted as invented) | 0 | 0 | 32 |
| Invented, legal but never graded by the engine | 0 | 0 | 15 |
| Invented, illegal in every position of the moment | 0 | 0 | 2 |
| Runs of moves spliced from different lines | 0 | 0 | 0 |
| Explanations with an invented move | 0/27 (0%) | 0/27 (0%) | 12/27 (44%) |
| Verdict contradicts the engine | 0/27 (0%) | 0/27 (0%) | 12/27 (44%) |
| Standing contradicts the engine | 0/27 (0%) | 0/27 (0%) | 7/27 (26%) |
| No answer (refused or failed) | 0 | 0 | 0 |

## By rating band (grounded as shipped / ungrounded: explanations with an invented move)

| Band | Grounded | Ungrounded |
|---|---|---|
| ~1100 | 0/9 (0%) | 3/9 (33%) |
| ~1550 | 0/9 (0%) | 6/9 (67%) |
| ~2200 | 0/9 (0%) | 3/9 (33%) |

Grounded answers that needed the retry: 0 of 27.
