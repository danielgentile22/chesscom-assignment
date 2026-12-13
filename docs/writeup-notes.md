# Notes for the write-up

Observations collected while building, to feed the README's limitations and next-steps sections.

## Grounding

- The verifier checks moves, the verdict and the standing. It can't check tactical claims made in prose. In the first live run (tenergy19, game live-189523119746), "`Nh4` hits your king's knight" is plausible but not something the Fact sheet states: computed threats cover only each candidate move, not the replies inside its line. Next step: compute threats for every move in each line, or have the model cite which fact each claim rests on.
- Allowed moves are checked as a set of move texts, not per position: a move from one line could be described as if it belonged to another. Rare in practice because each line is quoted whole.
- Bare pawn pushes written without backticks ("e4") can't be told apart from square names, so they're only checked when backticked. The prompt requires backticks for every move.

## Engine

- Multi-threaded Stockfish varies a little between runs (a 74% vs 76% win chance on the same move). Analysis is cached per game, so one review stays consistent.
- Pass 1 at depth 12 can miss a mistake that only shows at depth 18.
