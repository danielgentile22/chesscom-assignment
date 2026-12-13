# Notes for the write-up

Observations collected while building, to feed the README's limitations and next-steps sections.

## Grounding

- The verifier checks moves, the verdict and the standing. It can't check tactical claims made in prose. In the first live run (tenergy19, game live-189523119746), "`Nh4` hits your king's knight" is plausible but not something the Fact sheet states: computed threats cover only each candidate move, not the replies inside its line. Done (prompt v3): facts are now computed for every move of every line; citing facts per claim is still a next step.
- Done (prompt v3): allowed moves are kept per line, and a run of moves quoted together must follow one line in order. A single move quoted alone is still checked against all lines, since one move can't be attributed to a line.
- Bare pawn pushes written without backticks ("e4") can't be told apart from square names, so they're only checked when backticked. The prompt requires backticks for every move.

## Engine

- Multi-threaded Stockfish varies a little between runs (a 74% vs 76% win chance on the same move). Analysis is cached per game, so one review stays consistent.
- Pass 1 at depth 12 can miss a mistake that only shows at depth 18.
