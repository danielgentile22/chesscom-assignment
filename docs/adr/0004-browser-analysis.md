# Run both searches in the browser and select coaching positions before the deep search

A desktop reviewer should be able to study every move, even when the Reviewed
player made no large mistakes. Opening a review should reveal a stable move
list, graph and set of coaching positions. The web app therefore waits for
the review to finish behind a loading screen.

The browser runs Stockfish 19 lite in a single Web Worker. It scores every
position, then sends the lines to FastAPI. Python replays the original game,
checks the supplied lines for legality and selects up to three Key moments.
The browser deepens only these positions. A played move outside the top three
gets a restricted search at that same position. Python keeps the selected
positions even if the deeper classification changes. The first pass supplies
the continuous graph and the second pass supplies the coaching comparisons.

The earlier approach searched more candidates deeply before selecting three.
That could surface a subtle tactic the first pass misses, at a higher cost.
The browser build also trades some strength for a small download and a simple
local setup. Native Stockfish remains available for the CLI and evaluation.
Scores can vary between builds and with the time limits.

The app trusts the local browser to report scores honestly. The server checks
the positions and move legality but does not independently recompute the scores.
A hosted service would need a different trust model. The job limit in ADR 0003
now applies to coaching. Analysis and custom variations use the local device.
