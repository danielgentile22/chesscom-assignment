# Evaluation: grounded vs ungrounded explanations

27 Key moments from 9 games, three players (rapid ratings about 1100, 1550 and 2200). Model `claude-opus-5-5`. Every explanation is checked by the same verifier against the same Fact sheet.

| | Grounded, as shipped (after one retry) | Grounded, first answer | Engine only (verdict and best line, no Fact sheet) | Ungrounded baseline |
|---|---|---|---|---|
| Passed every check, quoting the game allowed | 27/27 (100%) | 27/27 (100%) | 26/27 (96%) | 7/27 (26%) |
| Passed the app's own check (Fact sheet moves only) | 27/27 (100%) | 27/27 (100%) | 17/27 (63%) | 2/27 (7%) |
| Moves mentioned | 322 | 322 | 124 | 113 |
| Outside the Fact sheet but played in the game (not counted as invented) | 0 | 0 | 16 | 32 |
| Invented, legal but never graded by the engine | 0 | 0 | 1 | 15 |
| Invented, illegal in every position of the moment | 0 | 0 | 0 | 2 |
| Runs of moves spliced from different lines | 0 | 0 | 0 | 0 |
| Explanations with an invented move | 0/27 (0%) | 0/27 (0%) | 1/27 (4%) | 12/27 (44%) |
| Verdict contradicts the engine | 0/27 (0%) | 0/27 (0%) | 0/27 (0%) | 12/27 (44%) |
| Standing contradicts the engine | 0/27 (0%) | 0/27 (0%) | 0/27 (0%) | 7/27 (26%) |
| No answer (refused or failed) | 0 | 0 | 0 | 0 |

## By rating band (explanations with an invented move)

| Band | Grounded | Engine only | Ungrounded |
|---|---|---|---|
| ~1100 | 0/9 (0%) | 0/9 (0%) | 3/9 (33%) |
| ~1550 | 0/9 (0%) | 1/9 (11%) | 6/9 (67%) |
| ~2200 | 0/9 (0%) | 0/9 (0%) | 3/9 (33%) |

Grounded answers that needed the retry: 0 of 27.
